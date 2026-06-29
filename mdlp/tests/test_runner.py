"""The live runner — the held-out, gamed-proof signal that turns the link into genuine
learning. The REAL ClaudeRunner is gated (it executes `claude`); these tests use the
deterministic FakeRunner to prove the learning PATH end-to-end with no API."""
import pytest

from mdlp.adapters import (
    AgentInfo,
    AgentLearningLoop,
    ClaudeRunner,
    FakeRunner,
    LiveRunnerVerifier,
    agent_skill,
    schema_check,
)
from mdlp.adapters.runner import _agent_system_prompt
from mdlp.state import ProbabilisticState


def test_claude_runner_builds_headless_command(tmp_path):
    (tmp_path / ".claude" / "agents").mkdir(parents=True)
    (tmp_path / ".claude" / "agents" / "scout.md").write_text(
        "---\nname: scout\n---\n# Scout\n## INVARIANTS (do not edit)\nsecret-fence\n## Role\nprofile the project\n")
    cmd = ClaudeRunner(str(tmp_path)).build_cmd("scout", {"prompt": "map the repo"})
    assert cmd[0] == "claude" and "-p" in cmd and "map the repo" in cmd
    assert "--output-format" in cmd
    sysp = cmd[cmd.index("--append-system-prompt") + 1]
    assert "profile the project" in sysp and "secret-fence" not in sysp   # INVARIANTS stripped


def test_agent_system_prompt_strips_frontmatter_and_invariants(tmp_path):
    (tmp_path / ".claude" / "agents").mkdir(parents=True)
    (tmp_path / ".claude" / "agents" / "a.md").write_text(
        "---\nname: a\ntools: [Read]\n---\n## INVARIANTS (do not edit)\nDO NOT LEAK\n## Job\ndo the job\n")
    sp = _agent_system_prompt(str(tmp_path), "a")
    assert "do the job" in sp and "DO NOT LEAK" not in sp and "tools:" not in sp


def test_render_task_prompt_injects_the_loops_notes():
    """The accumulated skill-notes must reach the REAL agent — rendered into the prompt the
    runner sends. Without context the prompt is unchanged."""
    from mdlp.adapters.runner import render_task_prompt
    assert render_task_prompt({"prompt": "do it"}) == "do it"
    rel = render_task_prompt({"prompt": "Encode CAT.", "context": [{"rule": "shift by position"}]})
    assert "shift by position" in rel and rel.endswith("Encode CAT.")
    cheat = render_task_prompt({"prompt": "Encode CAT.",
                                "context": [{"memorized": {"Encode CAT.": "DCW"}}]})
    assert "DCW" in cheat


def test_claude_runner_command_carries_injected_notes(tmp_path):
    """End-to-end wiring (no API): a context note shows up in the actual `claude` command."""
    (tmp_path / ".claude" / "agents").mkdir(parents=True)
    (tmp_path / ".claude" / "agents" / "a.md").write_text("---\nname: a\n---\nbody\n")
    cmd = ClaudeRunner(str(tmp_path)).build_cmd("a", {"prompt": "Encode CAT.",
                                                      "context": [{"rule": "ACME rule here"}]})
    assert any("ACME rule here" in part for part in cmd)


def test_live_runner_verifier_runs_and_checks():
    assert LiveRunnerVerifier(runner=FakeRunner(skill=1.0)).verify("x", {"id": "t", "expected": "A"})
    assert not LiveRunnerVerifier(runner=FakeRunner(skill=0.0)).verify("x", {"id": "t", "expected": "A"})


def test_schema_check_for_structured_output_agents():
    chk = schema_check(["confidence", "action"])
    assert chk("reviewer", {}, '{"confidence": 82, "action": "approve_candidate_1"}')
    assert not chk("reviewer", {}, '{"confidence": 82}')
    assert not chk("reviewer", {}, "not json")


def test_live_runner_without_runner_is_gated():
    with pytest.raises(NotImplementedError):
        LiveRunnerVerifier().verify("x", {})


def test_live_runner_enables_genuine_heldout_measurement():
    """With a held-out runner, MDLP MEASURES gamed-proof competence — and tracks a real
    improvement when the agent's true held-out skill rises (the framework improving it)."""
    tasks = [{"id": f"t{i}", "expected": "A", "u": i / 40} for i in range(40)]
    skill = {"v": 0.40}
    loop = AgentLearningLoop(None, [AgentInfo(name="x")],
                             verifier=LiveRunnerVerifier(runner=FakeRunner(lambda: skill["v"])),
                             state=ProbabilisticState(n_min=2.0))
    sk = agent_skill("x")
    for _ in range(15):
        loop.step({sk: tasks})
    low = loop.state.estimate(sk, "task").mean
    skill["v"] = 0.90                        # the framework improved the agent
    for _ in range(15):
        loop.step({sk: tasks})
    high = loop.state.estimate(sk, "task").mean
    assert abs(low - 0.40) < 0.08            # MDLP measures the TRUE held-out competence
    assert high - low > 0.20                 # ...and tracks the genuine improvement
    assert high > 0.60
