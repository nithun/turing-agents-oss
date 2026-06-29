"""state.py (B2) — the probabilistic competence field.

Per (skill, difficulty[, context]) cell we keep a DUAL Beta posterior:
  - mastery: slow-decay  (γ_slow → 1) — drives selection / exploration / promotion
  - drift:   fast-decay  (γ_fast)     — drives ONLY rollback ("am I regressing now")

Three invariants from the red-team (ALGORITHM-v0.2 §2–3):
  * n_min FLOOR — a single eval can never move ĉ by more than the tolerance ε
    (decay can't strand a cell at tiny effective-N where one obs swings the mean).
  * LP = SLOPE  — learning progress is the regression slope of ĉ over a window
    (NOT a difference of two small-sample means, which is mostly noise, RC-1).
  * significant() — the one gate primitive (Δ must clear margin + z·SE); a quantity
    that can't clear it does not drive a decision.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from .stores.schemas import Beta, Cell


def significant(delta: float, se: float, *, margin: float = 0.0, z: float = 2.0) -> bool:
    """True iff `delta` clears `margin + z·se`. The shared select/commit/rollback gate."""
    if se == float("inf"):
        return False
    return delta > margin + z * se


@dataclass
class Posterior:
    mean: float
    se: float
    n: float = 0.0


def linregress(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """Least-squares slope and the standard error of the slope. SE = inf for n < 3
    (under-powered — slope cannot be significant)."""
    n = len(xs)
    if n < 2:
        return 0.0, float("inf")
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return 0.0, float("inf")
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    if n < 3:
        return slope, float("inf")          # df = 0; not enough to be significant
    yhat = [my + slope * (x - mx) for x in xs]
    sse = sum((y - yh) ** 2 for y, yh in zip(ys, yhat))
    s2 = sse / (n - 2)
    return slope, math.sqrt(s2 / sxx)


class ProbabilisticState:
    """The growing competence field. Backed by a StateStore if given, else in-process."""

    def __init__(self, store=None, *, prior: tuple[float, float] = (1.0, 1.0),
                 gamma_slow: float = 0.995, gamma_fast: float = 0.9, n_min: float = 20.0):
        self.store = store
        self.prior = prior
        self.gamma_slow = gamma_slow
        self.gamma_fast = gamma_fast
        self.n_min = n_min
        self._mem: dict[str, Cell] = {}
        self._hist: dict[str, list[float]] = {}   # skill -> mastery-mean over updates (for LP)
        self._t = 0.0

    # -- cell access ---------------------------------------------------------
    def _key(self, s, d, ctx):
        return f"{s}|{d}|{ctx or ''}"

    def cell(self, skill: str, difficulty: str, context: Optional[str] = None) -> Cell:
        if self.store is not None:
            c = self.store.get(skill, difficulty, context)
            if c is not None:
                return c
        c = self._mem.get(self._key(skill, difficulty, context))
        if c is not None:
            return c
        a0, b0 = self.prior
        return Cell(skill=skill, difficulty=difficulty, context=context,
                    mastery=Beta(a0, b0), drift=Beta(a0, b0), n_eff=a0 + b0)

    def _save(self, cell: Cell) -> None:
        self._mem[cell.key] = cell
        if self.store is not None:
            self.store.put(cell)

    # -- the floored, decayed Bayesian update (eq.1) -------------------------
    def _decay_floor(self, beta: Beta, gamma: float) -> Beta:
        a, b = gamma * beta.alpha, gamma * beta.beta
        n = a + b
        if n < self.n_min:                 # FLOOR: rescale to n_min, preserving the mean
            if n > 0:
                scale = self.n_min / n
                a, b = a * scale, b * scale
            else:
                a = b = self.n_min / 2.0
        return Beta(a, b)

    def update(self, skill: str, difficulty: str, k_pass: int, k_fail: int,
               *, context: Optional[str] = None) -> Posterior:
        c = self.cell(skill, difficulty, context)
        mastery = self._decay_floor(c.mastery, self.gamma_slow)
        mastery = Beta(mastery.alpha + k_pass, mastery.beta + k_fail)
        drift = self._decay_floor(c.drift, self.gamma_fast)
        drift = Beta(drift.alpha + k_pass, drift.beta + k_fail)
        self._t += 1.0
        new = Cell(skill=skill, difficulty=difficulty, context=context,
                   mastery=mastery, drift=drift, n_eff=mastery.n_eff, updated_ts=self._t,
                   checkpoint_id=c.checkpoint_id)
        self._save(new)
        self._hist.setdefault(skill, []).append(mastery.mean)
        return Posterior(mastery.mean, math.sqrt(mastery.var), mastery.n_eff)

    # -- read models ---------------------------------------------------------
    def estimate(self, skill: str, difficulty: str, context: Optional[str] = None) -> Posterior:
        m = self.cell(skill, difficulty, context).mastery
        return Posterior(m.mean, math.sqrt(m.var), m.n_eff)

    def drift_estimate(self, skill: str, difficulty: str, context: Optional[str] = None) -> Posterior:
        d = self.cell(skill, difficulty, context).drift
        return Posterior(d.mean, math.sqrt(d.var), d.n_eff)

    def learning_progress(self, skill: str, *, window: int = 10) -> Posterior:
        """LP = posterior slope of mastery.mean over the last `window` updates."""
        hist = self._hist.get(skill, [])[-window:]
        xs = list(range(len(hist)))
        slope, se = linregress(xs, [float(y) for y in hist])
        return Posterior(slope, se, float(len(hist)))
