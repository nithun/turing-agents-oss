"""Shared fixtures + factories — the thin 'Frappe-like' helper layer.

Frappe's FrappeTestCase is just unittest + DB-rollback + record factories. We do the
same idea: pytest as the runner, plus factories that spin up a throwaway Turing
Agents project and an isolated control-plane home, so every test runs hermetically.
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest
import turing_core

REPO = Path(__file__).resolve().parents[1]
CLI = REPO / "app" / "cli" / "turing"


@pytest.fixture
def turing_home(tmp_path, monkeypatch):
    """Isolate the control-plane home (~/.turing-agents) into a temp dir.

    turing_core binds its paths at import; we repoint the module globals so each
    test gets a clean registry/state/dashboard. Also sets TURING_HOME for any
    subprocess (CLI) that imports the module fresh.
    """
    home = tmp_path / "turing"
    home.mkdir()
    for attr, val in {
        "CONFIG_DIR": home,
        "REGISTRY": home / "registry.json",
        "DASHBOARD": home / "dashboard.html",
        "STATE": home / "state.json",
        "FLEET_LOG": home / "FLEET-LOG.md",
        "FLEET_DISABLED": home / "DISABLED",
    }.items():
        monkeypatch.setattr(turing_core, attr, val)
    monkeypatch.setenv("TURING_HOME", str(home))
    return home


@pytest.fixture
def make_project(tmp_path):
    """Factory: a minimal but valid Turing Agents project on disk."""
    seq = {"n": 0}

    def _make(name="proj", profiled=False, backlog=2, blocked=1, lessons=3):
        seq["n"] += 1
        root = tmp_path / f"{name}{seq['n']}"
        (root / ".claude" / "agents").mkdir(parents=True)
        (root / ".claude" / "memory").mkdir(parents=True)
        (root / "tasks").mkdir()
        (root / "scripts").mkdir()
        (root / "CLAUDE.md").write_text("# project\n")
        (root / "VERSION").write_text("0.1.0\n")
        (root / "EVOLUTION-LOG.md").write_text("# Evolution log\n\n## 2026-06-22 — seeded\n- did stuff\n")
        (root / ".claude" / "memory" / "project-profile.md").write_text(
            "# Project profile\n" + ("" if profiled else "Status: UNPROFILED\n")
        )
        (root / ".claude" / "memory" / "lessons.md").write_text(
            "# lessons\n" + "".join(f"\n- L-{i:03d} — rule {i}." for i in range(1, lessons + 1)) + "\n"
        )
        board = ["# Task board", "", "## Backlog"]
        board += [f"| T-{i:03d} | task {i} | @you | |" for i in range(1, backlog + 1)]
        board += ["", "## Blocked"]
        board += [f"| T-{100 + i:03d} | blocked {i} | @you | waiting |" for i in range(1, blocked + 1)]
        board += ["", "## Done", "| T-900 | done | @you | 2026-06-22 | yes |", ""]
        (root / "tasks" / "BOARD.md").write_text("\n".join(board) + "\n")
        marker = root / "evolved.marker"
        ev = root / "scripts" / "evolve.sh"
        ev.write_text(f'#!/usr/bin/env bash\ntouch "{marker}"\n')  # stub: no claude
        ev.chmod(0o755)
        return {"root": root, "name": root.name, "path": str(root), "marker": marker,
                "backlog": backlog, "blocked": blocked, "lessons": lessons}

    return _make


@pytest.fixture
def run_cli(tmp_path):
    """Run the real `turing` CLI as a subprocess against an isolated home."""
    home = tmp_path / "cli-home"

    def _run(*args):
        env = {**os.environ, "TURING_HOME": str(home)}
        return subprocess.run([sys.executable, str(CLI), *args],
                              capture_output=True, text=True, env=env)

    _run.home = home
    return _run
