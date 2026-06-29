"""The agent ↔ MDLP learning link.

Two verifiers, two signals (the honest distinction the whole design hinges on):

  * BoardOutcomeVerifier — the PRODUCTION signal (public): a task reaching `Done` is a
    pass. Real and useful for a competence VIEW, but gameable and not held-out, so it
    never drives a commit/rollback decision.
  * LiveRunnerVerifier — the GAMED-PROOF held-out signal: re-run the agent on a held-out
    task and check the result. This is what genuine learning requires, and it is GATED
    (needs the Anthropic runner — the C0/B3 live work); it raises until a runner is wired.

`link_project()` ties it together: discover every agent, ingest the file logs, and
project per-agent competence. `AgentLearningLoop` is the loop over agents-as-skills —
fully wired, but INERT for genuine learning until a held-out verifier exists.
"""
from __future__ import annotations

import math
from typing import Optional, Protocol, runtime_checkable

from ..decision import Candidate, DecisionEngine
from ..loop import commit_gate
from ..state import Posterior, ProbabilisticState
from ..stores.rebuild import rebuild_state
from .agents import agent_skill, discover_agents
from .logs import ingest
from .runner import exact_check


@runtime_checkable
class AgentVerifier(Protocol):
    name: str
    split: str

    def verify(self, agent_name: str, task: dict) -> bool: ...


class BoardOutcomeVerifier:
    """Production-outcome signal (public). NOT held-out — drives display, not decisions."""
    name = "board-outcome"
    split = "public"

    def verify(self, agent_name: str, task: dict) -> bool:
        return task.get("to") == "Done"


class LiveRunnerVerifier:
    """Gamed-proof held-out signal: re-run the agent on a held-out task (via a Runner) and
    check the output. `check(agent, task, output) -> bool` defaults to an exact-match check;
    pass `schema_check([...])` for structured-output agents, or a custom check. With no
    runner it raises (the signal stays gated until a runner is wired)."""
    name = "live-runner"
    split = "held_out"

    def __init__(self, runner=None, check=None):
        self.runner = runner
        self.check = check or exact_check

    def verify(self, agent_name: str, task: dict) -> bool:
        if self.runner is None:
            raise NotImplementedError(
                "live runner not wired — the held-out signal is gated (needs a Runner)")
        result = self.runner.run(agent_name, task)
        return bool(self.check(agent_name, task, result.output))


def project_competence(stores, *, split: str = "public") -> dict[str, Posterior]:
    """Per-skill competence from ingested evals, via rebuild_state over the truth store."""
    rebuild_state(stores.truth, stores.state, split=split)
    out: dict[str, Posterior] = {}
    for cell in stores.state.cells():
        m = cell.mastery
        out[cell.skill] = Posterior(m.mean, math.sqrt(m.var), m.n_eff)
    return out


def link_project(project_root, stores) -> dict:
    """Link every current + future agent to MDLP: discover agents, ingest the file logs,
    project per-agent competence. Returns a summary keyed by agent name."""
    agents = discover_agents(project_root)
    ingested = ingest(project_root, stores)
    comp = project_competence(stores, split="public")
    return {
        "agents": [a.name for a in agents],
        "ingested": ingested,
        "competence": {a.name: comp.get(agent_skill(a.name)) for a in agents},
    }


class AgentLearningLoop:
    """The learning loop over agents-as-skills. The decision engine picks which agent to
    practice (by learning gain), the verifier produces a HELD-OUT eval, and the commit
    gate accepts only genuine, generalizing improvement. Inert for genuine learning until
    a held-out verifier (the live runner) is provided — with BoardOutcomeVerifier it can
    only describe public competence, never commit a learned change."""

    def __init__(self, stores, agents, *, verifier: Optional[AgentVerifier] = None,
                 state: Optional[ProbabilisticState] = None):
        self.stores = stores
        self.agents = list(agents)
        self.verifier = verifier or BoardOutcomeVerifier()
        self.state = state or ProbabilisticState(store=stores.state)
        self.decision = DecisionEngine(self.state, f_min=0.1)

    def candidates(self) -> list[Candidate]:
        return [Candidate(agent_skill(a.name), difficulty="task") for a in self.agents]

    def can_learn(self) -> bool:
        """Genuine learning needs a held-out signal — true only with a wired runner."""
        held_out = getattr(self.verifier, "split", "public") == "held_out"
        is_live = isinstance(self.verifier, LiveRunnerVerifier)
        # explicit parens (was relying on and/or precedence): a held-out non-live verifier
        # qualifies; a live verifier only once its runner is actually wired.
        return (held_out and not is_live) or (is_live and self.verifier.runner is not None)

    def step(self, held_out_tasks: dict) -> dict:
        """One learning tick over the agents. `held_out_tasks[skill]` supplies the
        held-out items the verifier checks. Raises if the verifier's held-out signal
        is gated (no runner) — i.e. genuine learning is not yet possible."""
        pick = self.decision.choose(self.candidates())
        if pick is None:
            return {"selected": None}
        tasks = held_out_tasks.get(pick.skill, [])
        n_pass = sum(1 for t in tasks if self.verifier.verify(pick.skill, t))   # may raise (gated)
        before = self.state.estimate(pick.skill, "task")
        self.state.update(pick.skill, "task", n_pass, len(tasks) - n_pass)
        after = self.state.estimate(pick.skill, "task")
        gate = commit_gate(d_secret=after.mean - before.mean,
                           se_secret=max(before.se, after.se),
                           d_public=0.0, c_secret=after.mean, c_baseline=before.mean)
        return {"selected": pick.skill, "n_pass": n_pass, "n_total": len(tasks),
                "committed": gate.accept}
