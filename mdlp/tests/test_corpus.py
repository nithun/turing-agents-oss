"""The GENUINE learning claim, made hermetic (P0). Unlike test_learning.py (which reads a
baked formula) and the old runner test (which faked the improvement by externally bumping
`skill`), here the loop's OWN accumulation — through DecisionEngine + a real Runner +
checker + commit gate — causally moves a held-out signal. The deterministic CorpusFakeRunner
stands in for `claude` so the PATH is provable for free; the real number comes from the
gated live runner (tests/integration/test_live_runner.py)."""
from mdlp.adapters.runner import exact_check
from mdlp.corpus import (
    CorpusFakeRunner,
    LiveLearningRun,
    _acme_cipher,
    default_corpus,
    run_b7,
)


def test_b7_learning_beats_no_learning_baseline_through_the_runner():
    """B7 GO: held-out competence measured BY RUNNING THE AGENT beats the no-learning
    baseline — and the rise is caused by the loop accumulating notes, not injected."""
    r = run_b7(CorpusFakeRunner(), n_ticks=20)
    assert r["runner"] == "CorpusFakeRunner"
    assert r["go"] is True
    assert r["held_out_learning"] > r["held_out_baseline"] + 0.15      # the B7 GO criterion
    assert r["held_out_learning"] > 0.70


def test_no_learning_baseline_stays_near_base():
    """The baseline arm injects no notes, so held-out stays at the agent's base competence —
    the gain in the learning arm is the loop's doing, not the runner's."""
    base = LiveLearningRun(default_corpus(), CorpusFakeRunner(base=0.10),
                           use_learning=False).run(20)
    assert base.mean_held() < 0.30


def test_no_gate_overfits_to_public():
    """Inject memorization (cheat) notes: without the commit gate, PUBLIC competence runs
    ahead of held-out (the RC-2 signature). The gate rejects cheat notes (held-out flat),
    so the gap is smaller — proving the gate, not the formula."""
    corpus = default_corpus()
    gated = LiveLearningRun(corpus, CorpusFakeRunner(), inject_cheat=True, use_gate=True).run(20)
    ungated = LiveLearningRun(corpus, CorpusFakeRunner(), inject_cheat=True, use_gate=False).run(20)
    assert ungated.mean_public_minus_held() > gated.mean_public_minus_held() + 0.05


def test_held_out_items_are_quarantined_from_retrieval():
    """RC-2: a held-out item id can never be returned into the context the agent sees."""
    run = LiveLearningRun(default_corpus(), CorpusFakeRunner()).run(10)
    retrieved_ids = {c.id for c in run.lib.retrieve("acme-cipher")}
    held_ids = {t.id for t in default_corpus().held_out}
    assert not (retrieved_ids & held_ids)


def test_corpus_is_real_and_checkable():
    """The corpus is genuinely checkable: exact_check passes on the right answer and fails on
    a wrong one — the same checker the loop and the live runner use."""
    corpus = default_corpus()
    held = corpus.tasks("acme-cipher", "held_out")[0]
    assert exact_check("x", {"expected": held.expected}, held.expected)
    assert not exact_check("x", {"expected": held.expected}, "__wrong__")
    assert _acme_cipher("CAT") == "DCW"                  # the rule is deterministic
    # held-out words never appear among the public words (genuinely unseen)
    pub_prompts = " ".join(t.prompt for t in corpus.public)
    assert all(t.prompt.split("word ")[1].split()[0] not in pub_prompts
               for t in corpus.held_out)


def test_same_loop_runs_with_any_runner_object():
    """The loop depends only on the Runner protocol — swap the stand-in for ClaudeRunner and
    nothing in the loop changes (the only test/prod difference is the agent)."""
    from mdlp.adapters.runner import Runner
    assert isinstance(CorpusFakeRunner(), Runner)        # structural: has .run(agent, task)
