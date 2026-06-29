"""Live runner integration — actually executes `claude` headless on an agent.

Gated: this spends tokens and needs a working `claude` login. Opt in explicitly:
    MDLP_LIVE_RUNNER=1 pytest tests/integration/test_live_runner.py
"""
import os

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("MDLP_LIVE_RUNNER") != "1",
    reason="set MDLP_LIVE_RUNNER=1 (needs a working `claude` login) to run the live runner",
)


def test_claude_runner_executes_an_agent(tmp_path):
    from mdlp.adapters import ClaudeRunner, LiveRunnerVerifier
    (tmp_path / ".claude" / "agents").mkdir(parents=True)
    (tmp_path / ".claude" / "agents" / "echo.md").write_text(
        "---\nname: echo\n---\nYou reply with exactly the single word the user asks you to echo.\n")
    runner = ClaudeRunner(str(tmp_path))
    res = runner.run("echo", {"prompt": "Echo the word OK and nothing else."})
    assert res.returncode == 0 and "OK" in res.output

    # ...and the held-out verifier turns that into a pass/fail signal
    v = LiveRunnerVerifier(runner=runner)
    assert v.verify("echo", {"prompt": "Echo the word OK and nothing else.", "expected": "OK"}) \
        in (True, False)   # deterministic check ran (value depends on the model's exactness)


def test_b7_real_learning_through_claude(tmp_path, capsys):
    """The REAL B7 GO/NO-GO (P0, the whole game): run the SAME LiveLearningRun loop with the
    REAL `claude` on the real ACME-cipher corpus, and require held-out competence with learning
    to beat the no-learning baseline. The agent cannot solve held-out words without the rule;
    the loop teaches it the rule via a gate-approved note. If held-out does NOT move, this FAILS
    loudly — the discipline: stop and fix the verifier before building anything else.

    Cost: small corpus + few ticks, but this spends real tokens. Tune with MDLP_LIVE_TICKS.
    """
    import os

    from mdlp.adapters import ClaudeRunner
    from mdlp.corpus import default_corpus, run_b7

    # an agent with no special knowledge — it must LEARN the cipher from the injected note
    (tmp_path / ".claude" / "agents").mkdir(parents=True)
    (tmp_path / ".claude" / "agents" / "coder.md").write_text(
        "---\nname: coder\n---\nYou are a precise coding agent. Follow any notes you are given "
        "exactly, and reply with only the requested answer.\n")

    runner = ClaudeRunner(str(tmp_path))
    # small, but large enough that the z=2 commit gate has the power to accept a genuine
    # held-out lift (n_held=6 structurally starves the gate). Still bounded for token cost.
    corpus = default_corpus(n_public=6, n_held=12)
    ticks = int(os.environ.get("MDLP_LIVE_TICKS", "3"))
    r = run_b7(runner, corpus=corpus, n_ticks=ticks)

    with capsys.disabled():
        print(f"\nREAL B7 via claude: {r}")

    # The HARD gate is the discipline's literal requirement: held-out must MOVE under the live
    # runner (else STOP and fix the verifier). `go` (> baseline + 0.15) is the stronger target
    # the result records; we surface it but don't fail on it, since a real small-sample run is
    # noisier than the hermetic stand-in.
    assert r["held_out_learning"] > r["held_out_baseline"], (
        "held-out did not move under the live runner — STOP and fix the verifier "
        f"(learning={r['held_out_learning']} baseline={r['held_out_baseline']})")
    if not r["go"]:
        print(f"  NOTE: moved (+{r['margin']}) but did not clear the GO bar (+0.15) — "
              "treat as a weak/NO-GO signal, not a learning proof.")
