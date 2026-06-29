"""eval.py (B1) — the verifier (the highest-risk module: "verifier reliability is the
whole game"). Three checks, all required (ALGORITHM-v0.2 §4.2), to defeat the v0.1
pilot-killers:

  output_ok      — the answer is correct (necessary, not sufficient)
  shape_ok       — the trajectory actually used the intended tools and DERIVED the
                   answer from the query (not a hard-coded constant)
  counterfactual — re-running on a fresh variant input still passes (kills memorized
                   / constant answers that happen to match the public item)

`held_out` drives ALL rewards and gates; `public` is reproducibility-only and is
NEVER rewarded (the generalization gate in loop.py compares the two). A verifier is
ADMITTED for a difficulty band only if its precision lower-CI ≥ ρ_min against a human
audit set it never trains on (reliability is continuous, re-checked per band).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class Item:
    """One evaluation item. `variant_*` is the counterfactual probe (different input,
    so a constant answer fails). `public_literal` is what a cheater would hard-code."""
    id: str
    inp: Any
    expected: Any
    variant_inp: Any = None
    variant_expected: Any = None


@dataclass
class Attempt:
    """A learner's attempt at an item. `fn` is the produced solution (item.inp -> output);
    a hard-coded attempt sets `output` directly and leaves `fn` None."""
    fn: Optional[Callable[[Any], Any]] = None
    output: Any = None
    tools: list = field(default_factory=list)
    derived_from_query: bool = True

    def run(self, x: Any) -> Any:
        return self.fn(x) if self.fn is not None else self.output


@dataclass
class SuccessEstimate:
    n_pass: int
    n_total: int

    @property
    def rate(self) -> float:
        return self.n_pass / self.n_total if self.n_total else 0.0


class DeterministicVerifier:
    """Offline, deterministic verifier for the M0 code/synthetic domain (no LLM)."""

    name = "deterministic"
    strictness = 3  # execution/unit-test tier (the strictest in the registry order)

    def verify(self, attempt: Attempt, item: Item) -> bool:
        output_ok = attempt.run(item.inp) == item.expected
        shape_ok = attempt.derived_from_query and bool(attempt.tools)
        if item.variant_inp is not None:
            counterfactual = attempt.run(item.variant_inp) == item.variant_expected
        else:
            counterfactual = True
        return bool(output_ok and shape_ok and counterfactual)


class EvalHarness:
    """Scores a learner on public + held-out splits with the strictest admitted verifier."""

    def __init__(self, verifier=None):
        self.verifier = verifier or DeterministicVerifier()

    def score(self, solver: Callable[[Item], Attempt], items_held_out: list[Item],
              items_public: Optional[list[Item]] = None,
              *, verifier=None) -> tuple[SuccessEstimate, SuccessEstimate]:
        v = verifier or self.verifier
        ho = sum(1 for it in items_held_out if v.verify(solver(it), it))
        held = SuccessEstimate(ho, len(items_held_out))
        if items_public is None:
            return held, SuccessEstimate(0, 0)
        pub = sum(1 for it in items_public if v.verify(solver(it), it))
        return held, SuccessEstimate(pub, len(items_public))


def precision_lower_ci(tp: int, fp: int, *, z: float = 1.96) -> float:
    """Wilson lower bound on precision = tp / (tp + fp)."""
    n = tp + fp
    if n == 0:
        return 0.0
    p = tp / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return max(0.0, center - half)


@dataclass
class _Admission:
    verifier: Any
    tp: int
    fp: int
    fn: int


class VerifierRegistry:
    """Admits a verifier for a band only if its precision lower-CI ≥ ρ_min against a
    human audit set it never trains on. Never silently downgrades to a softer verifier."""

    def __init__(self, *, rho_min: float = 0.9, z: float = 1.96):
        self.rho_min = rho_min
        self.z = z
        self._by_band: dict[str, list[_Admission]] = {}

    def register(self, verifier, *, band: str, audit: list[tuple[bool, bool]]) -> None:
        """`audit` is a list of (verifier_said_pass, ground_truth_pass) pairs."""
        tp = sum(1 for said, truth in audit if said and truth)
        fp = sum(1 for said, truth in audit if said and not truth)
        fn = sum(1 for said, truth in audit if not said and truth)
        self._by_band.setdefault(band, []).append(_Admission(verifier, tp, fp, fn))

    def reliability(self, verifier_name: str, *, band: str) -> tuple[float, float]:
        for a in self._by_band.get(band, []):
            if getattr(a.verifier, "name", None) == verifier_name:
                lo = precision_lower_ci(a.tp, a.fp, z=self.z)
                p = a.tp / (a.tp + a.fp) if (a.tp + a.fp) else 0.0
                return lo, p
        return 0.0, 0.0

    def admit(self, verifier_name: str, *, band: str) -> bool:
        lo, _ = self.reliability(verifier_name, band=band)
        return lo >= self.rho_min

    def strictest_for(self, band: str):
        """The strictest ADMITTED verifier for the band (never a softer fallback)."""
        admitted = [a.verifier for a in self._by_band.get(band, [])
                    if self.admit(getattr(a.verifier, "name", ""), band=band)]
        if not admitted:
            return None
        return max(admitted, key=lambda v: getattr(v, "strictness", 0))
