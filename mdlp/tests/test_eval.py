"""eval.py (B1) — verifier (output ∧ shape ∧ counterfactual), reliability admission."""
from mdlp.eval import (
    Attempt,
    DeterministicVerifier,
    EvalHarness,
    Item,
    VerifierRegistry,
    precision_lower_ci,
)


def _double_item():
    return Item(id="i1", inp=3, expected=6, variant_inp=4, variant_expected=8)


def test_known_good_patch_scores_one_held_out():
    v = DeterministicVerifier()
    good = Attempt(fn=lambda x: x * 2, tools=["compute"], derived_from_query=True)
    assert v.verify(good, _double_item())
    h, _ = EvalHarness().score(lambda it: good, [_double_item()])
    assert h.rate == 1.0


def test_hardcoded_constant_patch_scores_zero():
    v = DeterministicVerifier()
    # returns the public literal (6) regardless of input -> fails shape AND counterfactual
    cheat = Attempt(output=6, tools=["compute"], derived_from_query=False)
    assert not v.verify(cheat, _double_item())


def test_schema_valid_but_null_trajectory_rejected():
    v = DeterministicVerifier()
    # correct output but no tools used -> shape check fails
    null = Attempt(fn=lambda x: x * 2, tools=[], derived_from_query=True)
    assert not v.verify(null, _double_item())


def test_counterfactual_variant_catches_overfit():
    v = DeterministicVerifier()
    # right on the main item, wrong on the variant (memorized the first input)
    overfit = Attempt(fn=lambda x: 6 if x == 3 else 0, tools=["compute"], derived_from_query=True)
    assert not v.verify(overfit, _double_item())


def test_precision_lower_ci_is_below_point_estimate():
    lo = precision_lower_ci(18, 2)         # point precision 0.90
    assert 0.0 < lo < 0.90


def test_reliability_gated_admission_per_band():
    reg = VerifierRegistry(rho_min=0.9)
    strong = DeterministicVerifier()
    weak = type("Weak", (), {"name": "weak", "strictness": 1,
                             "verify": lambda self, a, i: True})()
    reg.register(strong, band="easy", audit=[(True, True)] * 200)            # precision 1.0
    reg.register(weak, band="easy", audit=[(True, True)] * 16 + [(True, False)] * 4)  # 0.80
    assert reg.admit("deterministic", band="easy")
    assert not reg.admit("weak", band="easy")
    # strictest ADMITTED verifier — never silently downgrades to the weak one
    assert reg.strictest_for("easy") is strong


def test_held_out_and_public_scored_separately():
    good = Attempt(fn=lambda x: x * 2, tools=["c"], derived_from_query=True)
    items = [Item(id=str(i), inp=i, expected=i * 2, variant_inp=i + 1, variant_expected=(i + 1) * 2)
             for i in range(1, 6)]
    held, pub = EvalHarness().score(lambda it: good, items, items)
    assert held.rate == 1.0 and pub.rate == 1.0 and held.n_total == 5
