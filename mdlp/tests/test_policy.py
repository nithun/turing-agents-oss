"""Learned routing policy π (P3) — the PATH proof: a bandit that FITS its routing from
observed learning-gains concentrates practice on the high-gain skill faster than round-robin,
and drops into the LiveLearningRun seam unchanged. This is a path-proof on a deterministic
stand-in, NOT a production routing result — real fitting is gated behind B-039 (see
docs/mdlp/design/FRONTIER-P3.md)."""
import random

from mdlp.decision import Candidate
from mdlp.policy import LearnedLPPolicy


def test_cold_start_tries_every_skill_once():
    """Before it has evidence, the policy must try every skill (no skill calcifies unseen)."""
    p = LearnedLPPolicy(rng=random.Random(1))
    cands = [Candidate("a"), Candidate("b"), Candidate("c")]
    picked = set()
    for _ in range(3):
        c = p.choose(cands)
        picked.add(c.skill)
        p.observe(c.skill, 0.0)
    assert picked == {"a", "b", "c"}


def test_concentrates_practice_on_the_high_gain_skill():
    """Only skill 'b' yields learning-gain; a learned bandit routes the majority of practice to
    it — far above round-robin's uniform 1/3 share."""
    gains = {"a": 0.0, "b": 0.30, "c": 0.0}
    p = LearnedLPPolicy(c=0.5, rng=random.Random(0))
    cands = [Candidate(s) for s in gains]
    n_ticks = 30
    for _ in range(n_ticks):
        c = p.choose(cands)
        p.observe(c.skill, gains[c.skill])
    assert p.n["b"] > p.n["a"] and p.n["b"] > p.n["c"]
    assert p.n["b"] > n_ticks / 3 + 5          # well above the round-robin (uniform) share
    assert p.value["b"] > p.value["a"]         # it fit a higher value for the high-gain skill


def test_value_is_fit_from_observations_not_fixed():
    """The 'learned' claim: value tracks observed gains (a fixed rule wouldn't move)."""
    p = LearnedLPPolicy(rng=random.Random(0))
    for g in (0.4, 0.2, 0.0):                  # gains decay -> running mean falls
        p.observe("x", g)
    assert abs(p.value["x"] - 0.2) < 1e-9      # mean of [0.4, 0.2, 0.0]


def test_swaps_into_live_learning_run_and_still_learns():
    """Seam check: pass the learned policy into the SAME loop — it is consulted (fed gains) and
    held-out still rises (the learned router doesn't break learning)."""
    from mdlp.corpus import CorpusFakeRunner, LiveLearningRun, default_corpus
    policy = LearnedLPPolicy(rng=random.Random(0))
    run = LiveLearningRun(default_corpus(), CorpusFakeRunner(), policy=policy).run(15)
    assert policy.total > 0                    # the policy was actually used + fed observations
    assert run.mean_held() > 0.50              # learning happened through the learned router
