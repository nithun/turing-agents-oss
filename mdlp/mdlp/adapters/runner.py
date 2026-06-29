"""The agent runner — execute a Turing agent on a HELD-OUT task to produce the
gamed-proof signal genuine learning needs.

`ClaudeRunner` invokes the `claude` CLI headless: it composes the agent's own system
prompt (`.claude/agents/<name>.md`) with the task and runs it, returning the agent's
output. This is the bridge from a *descriptive* competence view (production outcomes
from the logs) to *genuine* learning (re-run on held-out items + check).

⚠ Running the real runner executes the agent — it spends tokens, is non-deterministic,
and needs a working `claude` login. It is therefore GATED (never run by the unit tests).
`FakeRunner` is the deterministic stand-in that proves the learning PATH hermetically.
"""
from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional, Protocol, runtime_checkable


@dataclass
class RunResult:
    output: str
    returncode: int = 0
    raw: str = ""


@runtime_checkable
class Runner(Protocol):
    def run(self, agent_name: str, task: dict) -> RunResult: ...


def render_task_prompt(task: dict) -> str:
    """Compose the prompt the agent actually sees: the loop's retrieved skill-notes
    (`task['context']`) rendered as a preamble, then the task prompt. This is how the
    framework's accumulated learning reaches the REAL agent — without it, ClaudeRunner would
    ignore the notes and held-out could never move (the FakeRunner reads context directly, so
    only the live path needs this). A *relevant* note carries a `rule`; a *cheat* note carries
    a `memorized` answer map — both are passed through honestly so the gate can judge them."""
    base = task.get("prompt") or task.get("input") or ""
    ctx = task.get("context") or []
    lines = []
    for c in ctx:
        if not isinstance(c, dict):
            continue
        if c.get("rule"):
            lines.append(f"- {c['rule']}")
        for prompt_key, answer in (c.get("memorized") or {}).items():
            lines.append(f"- For \"{prompt_key}\" the answer is {answer}.")
    if not lines:
        return base
    return "You have these notes:\n" + "\n".join(lines) + "\n\n" + base


def _agent_system_prompt(project_root: str, agent_name: str) -> str:
    """The agent's body (frontmatter + the protected INVARIANTS fence stripped)."""
    p = Path(project_root) / ".claude" / "agents" / f"{agent_name}.md"
    if not p.exists():
        return ""
    text = p.read_text(errors="ignore")
    text = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.DOTALL)   # drop frontmatter
    text = re.sub(r"##\s*INVARIANTS.*?(?=\n##\s|\Z)", "", text, flags=re.DOTALL)  # drop fence
    return text.strip()


@dataclass
class ClaudeRunner:
    """Runs an agent on a task via the `claude` CLI headless. GATED — executes the agent."""
    project_root: str
    bin: str = "claude"
    timeout: int = 600
    extra_args: list = field(default_factory=list)

    def build_cmd(self, agent_name: str, task: dict) -> list:
        prompt = render_task_prompt(task)      # inject the loop's retrieved notes (the learning)
        cmd = [self.bin, "-p", prompt, "--output-format", "json", *self.extra_args]
        sys_prompt = _agent_system_prompt(self.project_root, agent_name)
        if sys_prompt:
            cmd += ["--append-system-prompt", sys_prompt]
        return cmd

    def run(self, agent_name: str, task: dict) -> RunResult:
        cmd = self.build_cmd(agent_name, task)
        proc = subprocess.run(cmd, cwd=self.project_root, capture_output=True,
                              text=True, timeout=self.timeout)
        text = proc.stdout
        rc = proc.returncode
        try:
            data = json.loads(proc.stdout)
            text = data.get("result") or data.get("text") or proc.stdout
            # a rate-limit / auth failure (e.g. 401/429) comes back as exit 0 with
            # is_error:true — surface it as a NONZERO returncode so callers don't mistake it
            # for a real (wrong) answer. (This silently scored rate-limited calls as failures.)
            if data.get("is_error"):
                rc = rc or 1
        except ValueError:
            pass
        return RunResult(output=text, returncode=rc, raw=proc.stdout)


@dataclass
class FakeRunner:
    """Deterministic runner for hermetic tests. `skill` (a float or a zero-arg callable
    returning one) is the agent's TRUE held-out competence in [0,1]; the runner answers a
    held-out item correctly with that probability, deterministically per item id — so the
    learning loop measures exactly `skill`, and competence rises when `skill` rises."""
    skill: Any = 0.7

    def run(self, agent_name: str, task: dict) -> RunResult:
        s = self.skill() if callable(self.skill) else float(self.skill)
        u = task.get("u")                      # a task's difficulty rank in [0,1)
        if u is None:
            import hashlib
            u = (int(hashlib.sha1(str(task.get("id", "")).encode()).hexdigest(), 16) % 1000) / 1000.0
        ok = u < s                              # solved iff the agent's skill clears it
        return RunResult(output=task.get("expected", "OK") if ok else "__wrong__")


def exact_check(agent_name: str, task: dict, output: str) -> bool:
    """Default held-out check: the agent's output matches the task's expected answer."""
    return str(output).strip() == str(task.get("expected", "")).strip()


def schema_check(required_keys: list[str]) -> Callable[[str, dict, str], bool]:
    """A stronger-than-judge held-out check for structured-output agents: the output is
    valid JSON carrying the required keys (e.g. a reviewer must emit a rubric object)."""
    def check(agent_name: str, task: dict, output: str) -> bool:
        try:
            data = json.loads(output)
        except (ValueError, TypeError):
            return False
        return isinstance(data, dict) and all(k in data for k in required_keys)
    return check
