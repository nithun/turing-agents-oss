"""policy.py (P3, learned routing) — a LEARNED routing policy π, swappable with the
hand-designed `DecisionEngine`.

`DecisionEngine.choose` follows a fixed rule (Thompson over the LP posterior + a coverage
floor + a significance gate, with hand-set constants). `LearnedLPPolicy` instead FITS its
own per-skill value estimates from observed learning-gains — a UCB bandit that learns which
skill to practice to maximize realized held-out improvement. It exposes the same
`choose(candidates)` interface so it drops into `corpus.LiveLearningRun` with no loop rewrite,
plus `observe(skill, gain)` for the loop to feed back the realized gain.

SCOPE (see docs/mdlp/design/FRONTIER-P3.md). This is a PATH-PROOF: on a stand-in where skills
have different remaining learning-gain, the policy concentrates practice on the high-gain skill
faster than round-robin. Fitting it on the REAL production signal — and any production routing
claim — is GATED behind B-039 (the real B7 run). Optimizing a synthetic metric is exactly the
P1 failure; this only proves the learned-routing PATH, deterministically and for free.
"""
from __future__ import annotations

import math
import random
from typing import Optional

from .decision import Candidate


class LearnedLPPolicy:
    """A UCB bandit over skills. `value[skill]` is the running mean of observed learning-gains
    (FIT from data — what makes it "learned"); the exploration bonus `c·sqrt(ln N / n)` decays
    with practice count, so every skill is tried (cold-start) and exploration tapers as
    evidence accrues. Pick = argmax(value + bonus)."""

    def __init__(self, *, c: float = 0.7, rng: Optional[random.Random] = None):
        self.c = c
        self.rng = rng or random.Random(0)
        self.value: dict[str, float] = {}
        self.n: dict[str, int] = {}
        self.total = 0

    def observe(self, skill: str, gain: float) -> None:
        """Update the fitted value of `skill` from a realized learning-gain (incremental mean)."""
        self.n[skill] = self.n.get(skill, 0) + 1
        prev = self.value.get(skill, 0.0)
        self.value[skill] = prev + (gain - prev) / self.n[skill]
        self.total += 1

    def _ucb(self, skill: str) -> float:
        n = self.n.get(skill, 0)
        if n == 0:
            return float("inf")                       # cold-start: try every skill once
        bonus = self.c * math.sqrt(math.log(self.total + 1) / n)
        return self.value.get(skill, 0.0) + bonus

    def choose(self, candidates: list[Candidate]) -> Optional[Candidate]:
        if not candidates:
            return None
        best, best_u = None, float("-inf")
        # shuffle so ties (notably the inf cold-start ties) don't bias toward list order
        for c in sorted(candidates, key=lambda _: self.rng.random()):
            u = self._ucb(c.skill)
            if u > best_u:
                best, best_u = c, u
        return best
