"""state.py (B2) — dual Beta posteriors, n_min floor, significance, LP-as-slope."""
import math

from mdlp.state import ProbabilisticState, linregress, significant


def test_significant_primitive():
    assert significant(0.10, 0.03)               # 0.10 > 2*0.03 = 0.06
    assert not significant(0.05, 0.03)           # 0.05 < 0.06
    assert not significant(0.10, 0.03, margin=0.05)   # 0.10 < 0.05 + 0.06
    assert not significant(1.0, float("inf"))    # under-powered -> never significant


def test_nmin_floor_caps_single_update_swing():
    st = ProbabilisticState(n_min=20.0, gamma_slow=0.9)
    # whatever the cell's history, a single eval can't move the mean by > ~1/(n_min+1)
    max_swing = 0.0
    for k_pass, k_fail in [(1, 0), (0, 1), (1, 0), (1, 0), (0, 1), (1, 0)]:
        before = st.estimate("s", "easy").mean
        st.update("s", "easy", k_pass, k_fail)
        max_swing = max(max_swing, abs(st.estimate("s", "easy").mean - before))
    assert max_swing <= 0.05


def test_lp_is_slope_robust_to_one_outlier():
    st = ProbabilisticState()
    for r in [0.40, 0.55, 0.70, 0.30, 0.80, 0.90]:     # rising trend with a dip outlier
        st.update("s", "easy", round(r * 20), 20 - round(r * 20))
    lp = st.learning_progress("s", window=6)
    assert lp.mean > 0                               # slope stays positive despite the outlier


def test_linregress_se_shrinks_with_more_points():
    _, se3 = linregress([0, 1, 2], [0.00, 0.12, 0.18])
    _, se6 = linregress([0, 1, 2, 3, 4, 5], [0.00, 0.12, 0.18, 0.32, 0.38, 0.52])
    assert se6 < se3                                 # the paired-items SE reduction


def test_lp_underpowered_is_insignificant():
    st = ProbabilisticState()
    st.update("s", "easy", 10, 10)
    st.update("s", "easy", 12, 8)                    # only 2 points -> df 0 -> se inf
    lp = st.learning_progress("s", window=10)
    assert lp.se == float("inf") and not significant(lp.mean, lp.se)


def test_estimate_se_shrinks_as_evidence_accumulates():
    st = ProbabilisticState(n_min=2.0)
    se0 = st.estimate("s", "easy").se
    for _ in range(40):
        st.update("s", "easy", 8, 2)
    se1 = st.estimate("s", "easy").se
    assert se1 < se0 and st.estimate("s", "easy").mean > 0.6
