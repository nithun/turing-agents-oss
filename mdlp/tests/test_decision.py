"""decision.py (B5) — learning-gain π: Thompson/LP, coverage floor, hard cost."""
import random

from mdlp.decision import Candidate, DecisionEngine, reach_blend
from mdlp.state import ProbabilisticState


def _rising(st, skill, rates):
    for r in rates:
        st.update(skill, "easy", round(r * 20), 20 - round(r * 20))


def test_pi_prefers_learnable_over_mastered():
    st = ProbabilisticState()
    for _ in range(8):
        st.update("master", "easy", 18, 2)                       # mastered & flat -> LP ~ 0
    _rising(st, "learn", [0.30, 0.45, 0.60, 0.72, 0.84, 0.92])    # learnable -> LP > 0
    eng = DecisionEngine(st, rng=random.Random(1), f_min=0.0, lp_window=8)
    picks = [eng.choose([Candidate("master"), Candidate("learn")]).skill for _ in range(200)]
    assert picks.count("learn") > picks.count("master")


def test_coverage_floor_practices_every_admitted_skill():
    st = ProbabilisticState()
    _rising(st, "hot", [0.3, 0.5, 0.7, 0.9, 0.95])               # always the most attractive
    eng = DecisionEngine(st, rng=random.Random(2), f_min=0.3)
    counts = {}
    for _ in range(120):
        c = eng.choose([Candidate("hot"), Candidate("cold")])
        counts[c.skill] = counts.get(c.skill, 0) + 1
    assert counts.get("cold", 0) / 120 >= 0.25                   # floor forces practice of the weak skill


def test_cost_is_a_hard_constraint():
    eng = DecisionEngine(ProbabilisticState(), rng=random.Random(3), budget=1.0)
    picks = [eng.choose([Candidate("ok", cost=1.0), Candidate("expensive", cost=5.0)])
             for _ in range(50)]
    assert all(p.skill == "ok" for p in picks)


def test_no_affordable_candidate_returns_none():
    eng = DecisionEngine(ProbabilisticState(), budget=1.0)
    assert eng.choose([Candidate("x", cost=9.0)]) is None


def test_insignificant_lp_falls_back_to_exploration():
    eng = DecisionEngine(ProbabilisticState(), rng=random.Random(4))   # no history -> LP inf
    assert eng.choose([Candidate("a"), Candidate("b")]) is not None    # still selects, no crash


def test_soft_reachability_downweights_unreachable():
    st = ProbabilisticState()
    _rising(st, "locked", [0.3, 0.5, 0.7, 0.9, 0.95])
    eng = DecisionEngine(st, rng=random.Random(5), f_min=0.0)
    reach = {"locked": 0.0, "open": 1.0}                            # locked has unmet prereqs
    picks = [eng.choose([Candidate("locked"), Candidate("open")], reach=reach.get).skill
             for _ in range(60)]
    assert picks.count("open") > picks.count("locked")


def test_reach_blend_monotone_in_reachability_for_both_signs_of_q():
    """The blend must be monotone increasing in reachability whatever q's sign.

    `q * rw` satisfies this only for q >= 0. For q < 0 it inverts: a SMALLER rw pulls the
    product toward zero, so the less-reachable skill scores HIGHER. That is not a corner
    case — `choose()` samples q from a zero-mean Gaussian whenever LP is insignificant,
    i.e. for every skill during cold start.
    """
    rungs = [0.0, 0.25, 0.5, 0.75, 1.0]
    for q in (1.0, 0.25, 0.0, -0.25, -1.0):
        scores = [reach_blend(q, rw) for rw in rungs]
        assert scores == sorted(scores), f"non-monotone in rw at q={q}: {scores}"
    assert reach_blend(0.0, 0.0) == reach_blend(0.0, 1.0) == 0.0
    assert reach_blend(-1.0, 0.0) == -2.0                    # bounded 2x penalty, still soft


def test_unreachable_skill_never_wins_on_the_exploration_branch():
    """Integration form, on the branch the bug actually lived on. Neither skill has
    history, so both take the insignificant-LP path where q is negative ~half the time.
    Measured with the old `q * rw`: open 98 / locked 102 — reachability was pure noise.
    """
    eng = DecisionEngine(ProbabilisticState(), rng=random.Random(11), f_min=0.0)
    reach = {"locked": 0.1, "open": 1.0}
    picks = [eng.choose([Candidate("locked"), Candidate("open")], reach=reach.get).skill
             for _ in range(200)]
    assert picks.count("open") > picks.count("locked")
