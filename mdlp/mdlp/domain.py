"""domain.py — a deterministic synthetic domain + an end-to-end learning run.

The live domain (B3) drives a real agent via the Anthropic runner on a code corpus
(out of scope for hermetic unit tests). This synthetic domain stands in for it so the
*learning machinery itself* can be proven offline: held-out success rises monotonically
with the number of RELEVANT skills the agent has in context, while a "cheat" lesson
raises only the PUBLIC split — exactly the memorization signature the commit gate must
catch. With this, the B7 GO/NO-GO criterion ("held-out competence beats a no-learning
baseline") becomes a deterministic unit test, no API and no database required.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .eval import SuccessEstimate
from .loop import commit_gate
from .memory import Context, SkillLibrary
from .state import Posterior, ProbabilisticState
from .stores.schemas import Beta


@dataclass
class SyntheticDomain:
    skills: list[str] = field(default_factory=lambda: ["a", "b"])
    base: float = 0.40        # success with no relevant context
    gain: float = 0.12        # held-out lift per relevant context item
    cheat_gain: float = 0.22  # public-only lift per cheat item (held-out unaffected)
    cap: float = 0.95

    def _counts(self, ctx: list[Context]) -> tuple[int, int]:
        relevant = sum(1 for c in ctx if (c.payload or {}).get("relevant"))
        cheat = sum(1 for c in ctx if (c.payload or {}).get("cheat"))
        return relevant, cheat

    def held_rate(self, n_relevant: int) -> float:
        return min(self.cap, self.base + self.gain * n_relevant)

    def public_rate(self, n_relevant: int, n_cheat: int) -> float:
        return min(self.cap, self.base + self.gain * n_relevant + self.cheat_gain * n_cheat)

    def evaluate(self, skill: str, ctx: list[Context], *, n_items: int = 20
                 ) -> tuple[SuccessEstimate, SuccessEstimate]:
        rel, cheat = self._counts([c for c in ctx if c.skill == skill])
        held = round(self.held_rate(rel) * n_items)
        pub = round(self.public_rate(rel, cheat) * n_items)
        return SuccessEstimate(held, n_items), SuccessEstimate(pub, n_items)


def _posterior(est: SuccessEstimate) -> Posterior:
    b = Beta(est.n_pass + 1, est.n_total - est.n_pass + 1)
    return Posterior(b.mean, math.sqrt(b.var), b.n_eff)


class LearningRun:
    """Runs the loop over the synthetic domain. Knobs isolate the contribution of each
    mechanism (the B7 ablations): retrieval and the validation/commit gate."""

    def __init__(self, domain: SyntheticDomain, *, use_retrieval: bool = True,
                 use_gate: bool = True, inject_cheat: bool = False,
                 n_eval: int = 20, n_trial: int = 200, n_min: float = 20.0):
        self.domain = domain
        self.use_retrieval = use_retrieval
        self.use_gate = use_gate
        self.inject_cheat = inject_cheat
        self.n_eval = n_eval
        self.n_trial = n_trial
        self.state = ProbabilisticState(n_min=n_min)
        self.lib = SkillLibrary()
        self.public_rate: dict[str, float] = {s: domain.base for s in domain.skills}

    def _retrieve(self, skill: str) -> list[Context]:
        return self.lib.retrieve(skill) if self.use_retrieval else []

    def run(self, n_ticks: int) -> "LearningRun":
        for t in range(n_ticks):
            # round-robin here is deliberate: this synthetic harness verifies the MACHINERY
            # (ablations need every skill practiced each tick). The GENUINE policy —
            # DecisionEngine.choose driving a real runner on a real corpus — lives in
            # corpus.LiveLearningRun (P0). See docs/mdlp/results/M0.md.
            for skill in self.domain.skills:                       # round-robin coverage

                ctx = self._retrieve(skill)
                held, pub = self.domain.evaluate(skill, ctx, n_items=self.n_eval)
                self.state.update(skill, "easy", held.n_pass, held.n_total - held.n_pass)
                self.public_rate[skill] = pub.rate

                cheat = self.inject_cheat and (t % 2 == 0)
                draft = self.lib.propose(skill=skill,
                                         payload={"relevant": not cheat, "cheat": cheat})
                trial = ctx + [Context(draft.id, skill, draft.payload)]
                h0, p0 = self.domain.evaluate(skill, ctx, n_items=self.n_trial)
                h1, p1 = self.domain.evaluate(skill, trial, n_items=self.n_trial)
                before, after = _posterior(h0), _posterior(h1)
                if self.use_gate:
                    g = commit_gate(d_secret=after.mean - before.mean,
                                    se_secret=max(before.se, after.se),
                                    d_public=p1.rate - p0.rate,
                                    c_secret=after.mean, c_baseline=before.mean)
                    if g.accept:
                        self.lib.add(Context(draft.id, skill, draft.payload))
                else:
                    self.lib.add(Context(draft.id, skill, draft.payload))
        return self

    def held_competence(self, skill: str) -> Posterior:
        return self.state.estimate(skill, "easy")

    def mean_held(self) -> float:
        return sum(self.held_competence(s).mean for s in self.domain.skills) / len(self.domain.skills)

    def mean_public_minus_held(self) -> float:
        """The memorization gap: how far public competence sits above held-out."""
        return sum(self.public_rate[s] - self.held_competence(s).mean
                   for s in self.domain.skills) / len(self.domain.skills)
