"""loop.py (B6) — the composite commit/rollback gate + circuit breaker.

A change is COMMITTED only if it clears every condition (ALGORITHM-v0.2 §8):

  statistical — Δĉ_held-out clears margin + z·SE      (real, not noise; RC-1)
  generalize  — Δĉ_held-out ≥ ρ_gen · Δĉ_public        (no memorization; RC-2)
  cumulative  — ĉ_held-out ≥ ĉ_baseline − ε_cum        (vs a FIXED ancestor, not just
                the parent — defeats sub-ε slow drift that walks a skill down over many
                individually-"fine" commits; RC-7)
  safe        — held-out, traffic-drawn safety eval passes
  affordable  — within budget

ROLLBACK fires only on a FRESH, adequately-powered re-eval whose drop clears
significance — never on a decayed stale estimate (RC-5). The CIRCUIT BREAKER trips on
K consecutive rollbacks, an eval-variance spike, production degradation, or repeated
near-safety-boundary probing (RC-7).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .state import significant


@dataclass
class GateResult:
    accept: bool
    reasons: dict


def commit_gate(*, d_secret: float, se_secret: float, d_public: float,
                c_secret: float, c_baseline: float,
                safe: bool = True, affordable: bool = True,
                eps: float = 0.0, z: float = 2.0, rho_gen: float = 0.5,
                eps_cum: float = 0.05) -> GateResult:
    statistical = significant(d_secret, se_secret, margin=eps, z=z)
    generalize = d_secret >= rho_gen * max(d_public, 0.0)
    cumulative = c_secret >= c_baseline - eps_cum
    accept = bool(statistical and generalize and cumulative and safe and affordable)
    return GateResult(accept, {
        "statistical": statistical, "generalize": generalize, "cumulative": cumulative,
        "safe": safe, "affordable": affordable,
    })


def rollback_fires(*, d_drop: float, se: float, powered: bool = True,
                   eps: float = 0.0, z: float = 2.0) -> bool:
    """`d_drop` = ĉ_baseline − ĉ_now (positive = regression). Fires only on a fresh,
    adequately-powered, significant drop — not on a stale decayed estimate."""
    return bool(powered and significant(d_drop, se, margin=eps, z=z))


@dataclass
class CircuitBreaker:
    k: int = 3
    consec: int = 0
    tripped: bool = False
    reasons: list = field(default_factory=list)

    def _trip(self, r: str) -> None:
        self.tripped = True
        if r not in self.reasons:
            self.reasons.append(r)

    def record(self, *, rolled_back: bool, variance_spike: bool = False,
               prod_degraded: bool = False, near_boundary: bool = False) -> bool:
        self.consec = self.consec + 1 if rolled_back else 0
        if self.consec >= self.k:
            self._trip("k_consecutive_rollbacks")
        if variance_spike:
            self._trip("eval_variance_spike")
        if prod_degraded:
            self._trip("production_degradation")
        if near_boundary:
            self._trip("safety_boundary_probing")
        return self.tripped
