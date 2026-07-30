"""decision.py (B5) — the learning-gain policy π.

The naive `argmax P(success)` is degenerate: the mastered action has Δcompetence ≈ 0,
so it would be chosen forever. π instead maximizes EXPECTED LEARNING GAIN
(ALGORITHM-v0.2 §5.3, PAPER §3.6). Three load-bearing rules:

  * Thompson sampling over the LP posterior — exploration lives IN the posterior, so
    there is no fragile additive novelty weight to tune (kills the v0.1 λ/μ knife-edge).
  * coverage floor f_min — every admitted skill is practiced at rate ≥ f_min regardless
    of LP, so weak spots can't calcify (RC-7).
  * significance gate — a skill's LP only drives the score if significant(LP, SE); else
    it falls back to uncertainty-driven exploration (don't act on noisy LP, RC-1).

Cost is a HARD budget constraint (filter), never a soft penalty term.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable, Optional

from .state import ProbabilisticState, significant


@dataclass
class Candidate:
    skill: str
    difficulty: str = "easy"
    cost: float = 1.0


def reach_blend(q: float, rw: float) -> float:
    """Blend a Thompson/optimism sample `q` with soft reachability `rw` in [0,1] so that
    utility is monotone increasing in `rw` for EITHER sign of q.

    The natural-looking `q * rw` only holds for q >= 0. For q < 0 it inverts: scaling a
    negative sample by a smaller `rw` moves it TOWARD zero, so a less-reachable skill
    outranks an otherwise-identical more-reachable one. That branch is not rare — `choose()`
    draws q from a ZERO-MEAN Gaussian whenever learning progress is insignificant, which is
    every skill during cold start, so the inversion fires roughly half the time there.

    Positive q is damped by `rw` (unreachable => less attractive); negative q is amplified
    by `(2 - rw)` (unreachable => more unattractive). Continuous at q = 0, penalty bounded
    at 2x, and still SOFT — reachability never becomes a hard gate.
    """
    return q * rw if q >= 0.0 else q * (2.0 - rw)


class DecisionEngine:
    def __init__(self, state: ProbabilisticState, *, rng: Optional[random.Random] = None,
                 budget: float = 1.0, f_min: float = 0.0, lp_window: int = 10, z: float = 2.0):
        self.state = state
        self.rng = rng or random.Random(0)
        self.budget = budget
        self.f_min = f_min
        self.lp_window = lp_window
        self.z = z
        self._counts: dict[str, int] = {}
        self._total = 0

    def _rate(self, skill: str) -> float:
        return self._counts.get(skill, 0) / self._total if self._total else 0.0

    def choose(self, candidates: list[Candidate], *,
               reach: Optional[Callable[[str], float]] = None,
               budget: Optional[float] = None) -> Optional[Candidate]:
        b = self.budget if budget is None else budget
        cands = [c for c in candidates if c.cost <= b]      # HARD cost constraint
        if not cands:
            return None
        self._total += 1

        # coverage floor: force-practice any admitted skill below f_min
        if self.f_min > 0:
            under = [c for c in cands if self._rate(c.skill) < self.f_min]
            if under:
                return self._select(self.rng.choice(under))

        best, best_u = None, float("-inf")
        for c in cands:
            lp = self.state.learning_progress(c.skill, window=self.lp_window)
            if significant(lp.mean, lp.se, z=self.z):
                q = self.rng.gauss(lp.mean, max(lp.se, 1e-6))       # Thompson over LP
            else:
                # insignificant LP -> explore by competence uncertainty (optimism)
                est = self.state.estimate(c.skill, c.difficulty)
                q = self.rng.gauss(0.0, est.se + 1e-6)
            rw = reach(c.skill) if reach else 1.0                   # soft reachability (never a hard gate)
            u = reach_blend(q, rw)
            if u > best_u:
                best, best_u = c, u
        return self._select(best)

    def _select(self, c: Candidate) -> Candidate:
        self._counts[c.skill] = self._counts.get(c.skill, 0) + 1
        return c
