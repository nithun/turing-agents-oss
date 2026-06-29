"""arena.py — the learn→route loop on REAL claude, as a rerunnable experiment.

Proves the production-relevant claim that a single hermetic test can't: when agents are
GENUINELY differentiated, competence routing (per task-kind) beats both round-robin and any
single agent. Two specialists each hold a DIFFERENT made-up rule, so it's a clean double
dissociation — neither is good at both kinds, which is exactly the regime where "which agent?"
is a real decision (the regime the project's own history lacks).

Honesty:
  * outcomes are DETERMINISTICALLY checked (each rule is computable here) — no LLM judge;
  * the competence gap is REAL, not injected — it emerges from the agents' actual prompts,
    measured by running them; routing only sees the measured outcomes;
  * cost is bounded: the (agent × task) outcome matrix is built ONCE with real claude, then
    every policy (routing / round-robin / best-single) is evaluated offline on that matrix.

Run (needs a `claude` login / token):  MDLP_ARENA=1 python -m mdlp.cli  ... (see run_arena()).
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from .adapters.runner import ClaudeRunner
from .route import route
from .state import ProbabilisticState
from .adapters.agents import agent_skill


# --- two made-up, deterministic rules. Each is TRIVIALLY + RELIABLY computable by the model
# (no multi-step arithmetic — earlier rules with per-position multiplication made even the
# "specialist" miscompute, polluting the competence signal). They are DISTINCT, so an agent
# applying the WRONG rule fails — a clean double dissociation that the model executes perfectly.
def acme(word: str) -> str:
    """reverse the letters, uppercase."""
    return word.upper()[::-1]


def zeta(word: str) -> str:
    """repeat each letter twice in place, uppercase ('ab' -> 'AABB')."""
    return "".join(c * 2 for c in word.upper())


KINDS = {
    "acme": (acme, "ACME rule: REVERSE the order of the letters in the word, and uppercase "
                   "(e.g. 'cat' -> 'TAC'). Reply with ONLY the result."),
    "zeta": (zeta, "ZETA rule: REPEAT each letter of the word twice in place, and uppercase "
                   "(e.g. 'cat' -> 'CCAATT'). Reply with ONLY the result."),
}
# each specialist KNOWS exactly one rule -> good at its kind, fails the other (double dissociation)
SPECIALISTS = {"acme-specialist": "acme", "zeta-specialist": "zeta"}


@dataclass
class Task:
    id: str
    kind: str
    word: str
    expected: str


def make_tasks(words: list[str]) -> list[Task]:
    out = []
    for w in words:
        for kind, (fn, _) in KINDS.items():
            out.append(Task(f"{kind}:{w}", kind, w, fn(w)))
    return out


def build_matrix(runner: ClaudeRunner, tasks: list[Task], *, throttle: float = 1.5) -> dict:
    """Run every (specialist, task) once on real claude; return {(agent, task_id): passed}.
    The specialist's rule is injected as context (render_task_prompt) — its genuine knowledge.
    Calls are SPACED (`throttle`s) + retried once: rapid-fire nested `claude` invocations get
    rate-limited, and a throttled error would otherwise be miscounted as a competence failure."""
    import time
    matrix = {}
    for agent in SPECIALISTS:
        rule = KINDS[SPECIALISTS[agent]][1]
        for t in tasks:
            payload = {"id": t.id, "expected": t.expected,
                       "prompt": f"Apply your rule to the word {t.word}. Reply with ONLY the result.",
                       "context": [{"rule": rule}]}      # the agent's specialty knowledge
            scored = False
            for attempt in range(3):
                res = runner.run(agent, payload)
                out = res.output.strip().strip("'\"")
                # a rate-limit / auth error is NOT a competence failure — retry it, and if it
                # never clears, RAISE (never silently score an error as a wrong answer — that
                # bug made a rate-limited burst look like 0/N competence).
                if res.returncode == 0 and "error" not in out.lower()[:40] and out:
                    norm = lambda s: "".join(str(s).upper().split())   # benign case/whitespace
                    matrix[(agent, t.id)] = norm(out) == norm(t.expected)
                    scored = True
                    break
                time.sleep(5 * (attempt + 1))
            if not scored:
                raise RuntimeError(
                    f"could not get a clean answer for {agent}/{t.id} after retries "
                    f"(likely rate-limited) — rerun when the window clears. Last output: {out[:80]!r}")
            time.sleep(throttle)
    return matrix


def evaluate(tasks: list[Task], matrix: dict, *, seed: int = 0) -> dict:
    """Offline policy eval on the prebuilt matrix. Split tasks train/test; learn per-(agent,kind)
    competence on train; on test compare competence-routing vs round-robin vs best-single-agent."""
    rng = random.Random(seed)
    idx = list(range(len(tasks))); rng.shuffle(idx)
    cut = max(1, len(tasks) // 2)
    train, test = idx[:cut], idx[cut:]
    agents = list(SPECIALISTS)

    # per-(agent, kind) competence, learned only from TRAIN outcomes
    state = ProbabilisticState(n_min=2.0)
    for i in train:
        t = tasks[i]
        for a in agents:
            ok = matrix[(a, t.id)]
            state.update(agent_skill(a), t.kind, 1 if ok else 0, 0 if ok else 1)

    # best-single-agent (the agent with the best TRAIN pass-rate overall)
    train_rate = {a: sum(matrix[(a, tasks[i].id)] for i in train) / len(train) for a in agents}
    best_single = max(agents, key=lambda a: train_rate[a])

    routed = rr = single = 0
    rr_t = 0
    for i in test:
        t = tasks[i]
        comp = {agent_skill(a): state.estimate(agent_skill(a), t.kind) for a in agents}  # per-kind
        pick = route(agents, comp, rng=random.Random(seed * 100 + i))["pick"]
        routed += matrix[(pick, t.id)]
        rr += matrix[(agents[rr_t % len(agents)], t.id)]; rr_t += 1
        single += matrix[(best_single, t.id)]
    n = len(test)
    return {"n_test": n, "train_rate": {a: round(r, 2) for a, r in train_rate.items()},
            "best_single_agent": best_single,
            "routing_pass": routed, "round_robin_pass": rr, "best_single_pass": single,
            "routing_beats_rr": routed > rr, "routing_beats_single": routed > single}


def run_arena(project_root: str, words: list[str], *, seed: int = 0) -> dict:
    """End-to-end: build the real-claude matrix over `words`, then evaluate the policies."""
    tasks = make_tasks(words)
    runner = ClaudeRunner(project_root)
    matrix = build_matrix(runner, tasks)
    per_agent = {a: sum(v for (ag, _), v in matrix.items() if ag == a) for a in SPECIALISTS}
    res = evaluate(tasks, matrix, seed=seed)
    res["matrix_pass_by_agent"] = {f"{a} (knows {SPECIALISTS[a]})": f"{p}/{len(tasks)}"
                                   for a, p in per_agent.items()}
    res["n_tasks"] = len(tasks)
    return res
