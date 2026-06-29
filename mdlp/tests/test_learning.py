"""The learning claim, made hermetic (the B7 GO/NO-GO criterion as a unit test).

No live API, no database: a deterministic synthetic domain where held-out success
provably rises with relevant context proves the loop *measures truth and improves it* —
and the two ablations show the gain comes from retrieval + the validation gate, not
from memorization.
"""
from mdlp.domain import LearningRun, SyntheticDomain


def test_held_out_competence_beats_no_learning_baseline():
    d = SyntheticDomain(skills=["a", "b"])
    learn = LearningRun(d, use_retrieval=True).run(30)
    base = LearningRun(d, use_retrieval=False).run(30)
    assert learn.mean_held() > base.mean_held() + 0.15      # the B7 GO criterion
    assert learn.mean_held() > 0.70


def test_ablation_no_retrieval_stays_flat():
    d = SyntheticDomain(skills=["a", "b"])
    base = LearningRun(d, use_retrieval=False).run(30)
    assert abs(base.mean_held() - d.base) < 0.08            # no retrieval -> no learning


def test_ablation_no_gate_overfits_to_public():
    d = SyntheticDomain(skills=["a", "b"])
    gated = LearningRun(d, inject_cheat=True, use_gate=True).run(20)
    ungated = LearningRun(d, inject_cheat=True, use_gate=False).run(20)
    # without the validation/commit gate, public competence runs ahead of held-out
    assert ungated.mean_public_minus_held() > gated.mean_public_minus_held() + 0.05
