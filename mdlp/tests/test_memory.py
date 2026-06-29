"""memory.py (B4) — held-out-clean retrieval, counterfactual credit, gated validate."""
from mdlp.memory import Context, SkillLibrary
from mdlp.state import Posterior


def test_retrieved_ctx_never_contains_held_out():
    lib = SkillLibrary()
    lib.add(Context(id="keep", skill="s"))
    lib.add(Context(id="secret", skill="s"))
    lib.mark_held_out({"secret"})
    got = {c.id for c in lib.retrieve("s")}
    assert "keep" in got and "secret" not in got


def test_counterfactual_credit_rewards_marginal_lift_and_decays_passengers():
    lib = SkillLibrary(l1_decay=0.05)
    lib.add(Context(id="useful", skill="s"))
    lib.add(Context(id="passenger", skill="s"))
    for _ in range(5):
        lib.credit({"useful": 0.3, "passenger": 0.0})   # leave-one-out marginal lift
    assert lib.weight("useful") > lib.weight("passenger")
    assert lib.weight("passenger") < 1.0                # rode along without helping -> decays out


def test_validate_keeps_only_significant_held_out_gain():
    lib = SkillLibrary()
    good = lib.propose(skill="s")
    assert lib.validate(good, before=Posterior(0.40, 0.03), after=Posterior(0.56, 0.03))
    assert len(lib) == 1
    noise = lib.propose(skill="s")
    assert not lib.validate(noise, before=Posterior(0.40, 0.03), after=Posterior(0.42, 0.03))
    assert len(lib) == 1                                 # unchanged — noise rejected


def test_retrieve_orders_by_weight():
    lib = SkillLibrary()
    lib.add(Context(id="low", skill="s"), weight=1.0)
    lib.add(Context(id="high", skill="s"), weight=1.0)
    lib.credit({"high": 0.5})
    assert lib.retrieve("s", k=1)[0].id == "high"
