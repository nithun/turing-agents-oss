"""Tests for the control-plane core engine."""
import json
import time
from pathlib import Path

import pytest

import turing_core


def test_is_turing_repo(make_project, tmp_path):
    p = make_project()
    assert turing_core.is_turing_repo(p["root"])
    assert not turing_core.is_turing_repo(tmp_path / "nope")


def test_scaffold_installs_the_integration_hooks(tmp_path):
    """Scaffolding a plain folder = establishing the Claude↔Turing integration. It must
    write the hooks (settings.json) + a clean board + breaker, not just CLAUDE.md/agents."""
    proj = tmp_path / "plainproj"; proj.mkdir()
    (proj / "README.md").write_text("a non-Turing project\n")
    turing_core.scaffold(str(proj))
    assert (proj / "CLAUDE.md").exists()
    assert (proj / ".claude" / "agents").is_dir()
    assert (proj / ".claude" / "settings.json").exists()          # the active glue (hooks)
    assert (proj / ".claude" / "memory" / "circuit-breaker.json").exists()
    assert (proj / "tasks" / "BOARD.md").exists()
    assert (proj / "skills").is_dir()
    assert turing_core.is_turing_repo(proj)


def test_scaffold_preserves_an_existing_project_claude_md(tmp_path):
    """Grafting the framework into a project that already has its OWN CLAUDE.md (its
    conventions / non-negotiables) must NEVER clobber it — same rule as settings.json.
    Regression for the acme-os graft (an example project with strict non-negotiables
    in its CLAUDE.md)."""
    proj = tmp_path / "ownclaude"; proj.mkdir()
    own = "# My project\n\nNon-negotiable: never do X.\n"
    (proj / "CLAUDE.md").write_text(own)
    turing_core.scaffold(str(proj))
    assert (proj / "CLAUDE.md").read_text() == own          # untouched
    assert (proj / ".claude" / "agents").is_dir()           # framework still grafted
    assert turing_core.is_turing_repo(proj)


def test_enable_daemon_heals_project_missing_framework_scripts(tmp_path, monkeypatch):
    """Regression (legacy-project case): an older Turing project can have agents+CLAUDE.md and its
    OWN scripts/ but none of the framework daemon scripts. 'Enable 24/7' must graft the
    missing ones (preserving the project's own) instead of raising FileNotFoundError."""
    proj = tmp_path / "proj"
    (proj / ".claude" / "agents").mkdir(parents=True)
    (proj / "CLAUDE.md").write_text("# project\n")
    (proj / "scripts").mkdir()
    (proj / "scripts" / "my_own.py").write_text("# the project's own script\n")
    monkeypatch.setattr(turing_core.subprocess, "Popen", lambda *a, **k: None)   # don't run install.sh
    turing_core.enable_daemon({"path": str(proj), "name": "proj"})
    assert (proj / "scripts" / "install.sh").exists()                            # framework script grafted
    assert (proj / "scripts" / "launchd").is_dir()                               # launchd template grafted
    assert (proj / "scripts" / "my_own.py").read_text().startswith("# the project's own")  # preserved


def test_task_priorities_and_labels_roundtrip(turing_home, make_project):
    """Phase 1 issue-richness: priority + labels persist through the board markdown."""
    p = make_project(backlog=0, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    r = turing_core.task_add(e, "ship it", "@you", priority="Urgent", labels=["release", "p0"])
    assert r["priority"] == "Urgent" and r["labels"] == ["release", "p0"]
    got = next(t for t in turing_core.task_list(e) if t["id"] == r["id"])
    assert got["priority"] == "Urgent" and got["labels"] == ["release", "p0"]
    # update via task_set, and confirm a move preserves them
    turing_core.task_set(e, r["id"], priority="Low", labels=["later"])
    turing_core.task_move(e, r["id"], "In Progress")
    got = next(t for t in turing_core.task_list(e) if t["id"] == r["id"])
    assert got["priority"] == "Low" and got["labels"] == ["later"] and got["status"] == "In Progress"
    # bad priority rejected
    with pytest.raises(ValueError):
        turing_core.task_set(e, r["id"], priority="Critical")


def test_task_comments_thread(turing_home, make_project):
    """Phase 2 issue-richness: comments are a file-native append-only activity thread
    (tasks/comments.jsonl), surfaced per-task in the app model, logged to audit.jsonl."""
    p = make_project(backlog=1, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    c1 = turing_core.task_comment(e, "T-001", "starting on this", "scout")
    c2 = turing_core.task_comment(e, "T-001", "@feature-builder over to you", "@you")
    assert c1["author"] == "scout" and c2["author"] == "@you"
    thread = turing_core.task_comments(e, "T-001")
    assert [c["body"] for c in thread] == ["starting on this", "@feature-builder over to you"]
    # comments.jsonl is the file-native store; audit.jsonl gets a 'comment' event per post
    assert (Path(p["path"]) / "tasks" / "comments.jsonl").exists()
    audit = (Path(p["path"]) / ".claude" / "memory" / "audit.jsonl").read_text(encoding="utf-8")
    assert audit.count('"action": "comment"') == 2
    # non-ASCII body/author round-trips intact (UTF-8 on both comments.jsonl + audit writes)
    turing_core.task_comment(e, "T-001", "handing off → @scout 日本語", "@scout")
    reread = turing_core.task_comments(e, "T-001")
    assert reread[-1]["body"] == "handing off → @scout 日本語"
    assert reread[-1]["author"] == "@scout"
    # unknown task and empty body are rejected
    with pytest.raises(ValueError):
        turing_core.task_comment(e, "T-999", "ghost")
    with pytest.raises(ValueError):
        turing_core.task_comment(e, "T-001", "   ")


def test_app_model_attaches_comments_to_tasks(turing_home, make_project):
    """app_model exposes each task's thread so the dashboard drawer can render it; tasks
    without comments default to an empty list (backward compatible)."""
    p = make_project(backlog=2, blocked=0)
    turing_core.register(p["path"])
    e = {"name": p["name"], "path": p["path"]}
    turing_core.task_comment(e, "T-001", "first note")
    m = turing_core.app_model()
    t1 = next(t for t in m["tasks"] if t["id"] == "T-001")
    t2 = next(t for t in m["tasks"] if t["id"] == "T-002")
    assert len(t1["comments"]) == 1 and t1["comments"][0]["body"] == "first note"
    assert t2["comments"] == []


def test_board_backward_compatible_parse(turing_home, make_project):
    """Old 3-column rows (no Priority/Labels/Due) still parse — priority→Medium, labels→[],
    due→""."""
    p = make_project(backlog=0, blocked=0)
    board = Path(p["path"]) / "tasks" / "BOARD.md"
    board.write_text("# Task board\n\n## Backlog\n| ID | Title | Assignee |\n|---|---|---|\n"
                     "| T-001 | legacy task | @you |\n")
    t = next(t for t in turing_core.task_list({"path": p["path"]}) if t["id"] == "T-001")
    assert t["priority"] == "Medium" and t["labels"] == [] and t["due"] == "" \
        and t["title"] == "legacy task"


def test_task_due_date_roundtrip(turing_home, make_project):
    """Issue-richness: a task's due date persists through the board markdown, can be set and
    cleared via task_set, survives a move, and rejects a malformed value."""
    p = make_project(backlog=0, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    r = turing_core.task_add(e, "ship it", "@you", priority="High", labels=["rel"], due="2026-07-01")
    assert r["due"] == "2026-07-01"
    got = next(t for t in turing_core.task_list(e) if t["id"] == r["id"])
    assert got["due"] == "2026-07-01"
    # update the due date, and confirm a move preserves it
    turing_core.task_set(e, r["id"], due="2026-08-15")
    turing_core.task_move(e, r["id"], "In Progress")
    got = next(t for t in turing_core.task_list(e) if t["id"] == r["id"])
    assert got["due"] == "2026-08-15" and got["status"] == "In Progress" and got["priority"] == "High"
    # clearing: due="" removes it
    cleared = turing_core.task_set(e, r["id"], due="")
    assert cleared["due"] == ""
    got = next(t for t in turing_core.task_list(e) if t["id"] == r["id"])
    assert got["due"] == ""
    # malformed dates rejected (both on add and set)
    with pytest.raises(ValueError):
        turing_core.task_set(e, r["id"], due="next tuesday")
    with pytest.raises(ValueError):
        turing_core.task_add(e, "bad", "@you", due="07/01/2026")
    # well-formed but impossible calendar dates are rejected too
    with pytest.raises(ValueError):
        turing_core.task_add(e, "bad", "@you", due="2026-13-99")
    with pytest.raises(ValueError):
        turing_core.task_set(e, r["id"], due="2026-00-00")


def test_board_5column_rows_parse_without_due(turing_home, make_project):
    """Rows written before the Due column (5 cells: Priority+Labels, no Due) still parse —
    due defaults to "" and the other fields survive."""
    p = make_project(backlog=0, blocked=0)
    board = Path(p["path"]) / "tasks" / "BOARD.md"
    board.write_text("# Task board\n\n## Backlog\n| ID | Title | Assignee | Priority | Labels |\n"
                     "|---|---|---|---|---|\n"
                     "| T-001 | mid-era task | @you | High | bug, p1 |\n")
    t = next(t for t in turing_core.task_list({"path": p["path"]}) if t["id"] == "T-001")
    assert t["priority"] == "High" and t["labels"] == ["bug", "p1"] and t["due"] == ""


def test_task_description_roundtrip(turing_home, make_project):
    """Tasks carry a Markdown description (tasks/<id>.md), exposed on the model."""
    import pytest
    p = make_project(backlog=1, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    turing_core.task_set_description(e, "T-001", "Build the **thing**.\n- step 1")
    assert "Build the **thing**" in turing_core.task_description(e, "T-001")
    turing_core.register(p["path"])
    t = next(t for t in turing_core.app_model()["tasks"] if t["id"] == "T-001")
    assert "step 1" in t["description"]                       # attached to the model
    with pytest.raises(ValueError):
        turing_core.task_set_description(e, "T-999", "x")     # unknown task


def test_skill_content_reads_and_sanitizes(turing_home, make_project):
    """The skill detail view: read a SKILL.md, tolerate missing, reject path traversal."""
    import pytest
    p = make_project()
    sk = Path(p["path"]) / "skills" / "my-skill"; sk.mkdir(parents=True)
    (sk / "SKILL.md").write_text("# Skill\nbody → here\n", encoding="utf-8")
    e = {"path": p["path"]}
    assert "body → here" in turing_core.skill_content(e, "my-skill")["content"]
    assert turing_core.skill_content(e, "nope")["content"] == ""        # missing -> empty
    with pytest.raises(ValueError):
        turing_core.skill_content(e, "../../etc/passwd")                # traversal rejected


def test_render_app_survives_ascii_locale(tmp_path):
    """Regression for the packaged-.app bug: a bundle runs under an ASCII locale, so
    render_app MUST read dashboard.html as explicit UTF-8 or every page 500s on the non-ASCII
    glyphs (→ · ⌘ …). Reproduce the locale in a subprocess and assert it doesn't crash."""
    import os
    import subprocess
    import sys
    from pathlib import Path
    repo = Path(turing_core.__file__).resolve().parents[2]
    env = {**os.environ, "TURING_HOME": str(tmp_path), "LC_ALL": "C", "LANG": "C",
           "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"}
    code = ("import sys; sys.path.insert(0, 'app/core'); import turing_core as c; "
            "h = c.render_app(); assert '\\u2192' in h; print(len(h))")
    r = subprocess.run([sys.executable, "-c", code], cwd=str(repo), env=env,
                       capture_output=True, text=True)
    assert r.returncode == 0, f"render_app crashed under ASCII locale:\n{r.stderr}"


def test_board_and_comment_writes_survive_ascii_locale(tmp_path):
    """Write-path companion to test_render_app_survives_ascii_locale: under a bundle's ASCII
    locale, task_add (board write_text, emits → arrows) and task_comment (comments.jsonl +
    audit.jsonl writes, non-ASCII body) MUST be explicit UTF-8 or they raise UnicodeEncodeError
    — the IX-040 crash class on the write side. Reproduce the locale in a subprocess."""
    import os
    import subprocess
    import sys
    from pathlib import Path
    repo = Path(turing_core.__file__).resolve().parents[2]
    proj = tmp_path / "proj"
    (proj / ".claude" / "agents").mkdir(parents=True)
    (proj / ".claude" / "memory").mkdir(parents=True)
    (proj / "tasks").mkdir()
    (proj / "tasks" / "BOARD.md").write_text(
        "# Task board\n\n## Backlog\n| ID | Title | Assignee |\n|---|---|---|\n", encoding="utf-8")
    env = {**os.environ, "LC_ALL": "C", "LANG": "C",
           "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"}
    code = (
        "import sys; sys.path.insert(0, 'app/core'); import turing_core as c; "
        f"e = {{'name': 'proj', 'path': {str(proj)!r}}}; "
        "t = c.task_add(e, 'handle \\u65e5\\u672c\\u8a9e \\u2192 case'); "
        "c.task_comment(e, t['id'], 'handing off \\u2192 @scout \\u65e5\\u672c\\u8a9e', '@scout'); "
        "thread = c.task_comments(e, t['id']); "
        "assert thread[-1]['body'] == 'handing off \\u2192 @scout \\u65e5\\u672c\\u8a9e', thread; "
        "print('ok')"
    )
    r = subprocess.run([sys.executable, "-c", code], cwd=str(repo), env=env,
                       capture_output=True, text=True)
    assert r.returncode == 0, f"board/comment writes crashed under ASCII locale:\n{r.stderr}"


def test_app_model_carries_single_sourced_version(turing_home):
    """The app version is single-sourced from VERSION (no more hardcoded 0.4.0 drift)."""
    m = turing_core.app_model()
    assert m["app_version"] == turing_core._app_version()
    assert m["app_version"]                                 # non-empty


def test_discover_claude_projects(tmp_path, monkeypatch):
    """Discovery resolves the real cwd from a transcript and flags turing/registered."""
    fake_home = tmp_path / "home"
    pdir = fake_home / ".claude" / "projects" / "-Users-me-proj"
    pdir.mkdir(parents=True)
    real = tmp_path / "realproj"; real.mkdir()
    (pdir / "sess.jsonl").write_text(json.dumps({"type": "user", "cwd": str(real)}) + "\n")
    monkeypatch.setenv("HOME", str(fake_home))
    found = turing_core.discover_claude_projects()
    hit = [p for p in found if p["path"] == str(real)]
    assert hit and hit[0]["turing"] is False and hit[0]["registered"] is False


def test_register_list_find_unregister(turing_home, make_project):
    p = make_project()
    r = turing_core.register(p["path"])
    assert r["already"] is False
    assert turing_core.register(p["path"])["already"] is True  # idempotent
    assert len(turing_core.load_registry()) == 1
    assert turing_core.find(p["name"])["path"] == p["path"]
    assert turing_core.unregister(p["name"]) is True
    assert turing_core.unregister(p["name"]) is False
    assert turing_core.load_registry() == []


def test_register_rejects_non_repo(turing_home, tmp_path):
    bad = tmp_path / "empty"
    bad.mkdir()
    try:
        turing_core.register(str(bad))
        assert False, "should have raised"
    except ValueError:
        pass


def test_project_status_fields(turing_home, make_project):
    p = make_project(profiled=False, backlog=2, blocked=1, lessons=3)
    s = turing_core.project_status({"name": p["name"], "path": p["path"]})
    assert s["exists"] and s["profiled"] is False
    assert s["open_tasks"] == p["backlog"] + p["blocked"]   # open = non-Done rows
    assert s["lessons"] == 3
    assert s["version"] == "0.1.0"
    assert "seeded" in s["last_evolution"]


def test_status_missing_repo(turing_home, make_project):
    p = make_project()
    import shutil
    shutil.rmtree(p["root"])
    s = turing_core.project_status({"name": p["name"], "path": p["path"]})
    assert s["exists"] is False


def test_count_blocked(make_project):
    p = make_project(blocked=2)
    board = (p["root"] / "tasks" / "BOARD.md").read_text()
    assert turing_core._count_blocked_tasks(board) == 2


def test_pause_resume(turing_home, make_project):
    p = make_project()
    e = {"name": p["name"], "path": p["path"]}
    turing_core.pause(e)
    assert turing_core.project_status(e)["daemon"] == "paused"
    turing_core.resume(e)
    assert turing_core.project_status(e)["daemon"] != "paused"


def test_dashboard_render(turing_home, make_project):
    turing_core.register(make_project()["path"])
    path = turing_core.write_dashboard()
    html = path.read_text()
    assert "Turing Agents" in html and "<table" in html


def test_conduct_status_only(turing_home, make_project, monkeypatch):
    turing_core.register(make_project()["path"])
    called = []
    monkeypatch.setattr(turing_core, "evolve", lambda e: called.append(e))
    r = turing_core.conduct(trigger_evolve=False)
    assert r["disabled"] is False
    assert called == []                       # never evolves in status-only
    assert turing_core.DASHBOARD.exists()
    assert turing_core.FLEET_LOG.exists()


def test_conduct_triggers_evolve_on_new_activity(turing_home, make_project, monkeypatch):
    turing_core.register(make_project()["path"])
    called = []
    monkeypatch.setattr(turing_core, "evolve", lambda e: called.append(e["name"]))
    monkeypatch.setattr(turing_core, "_newest_transcript_mtime", lambda path: time.time() + 1e6)
    r = turing_core.conduct(trigger_evolve=True)
    assert called, "evolve should fire when there is new activity"
    assert any(x["action"] == "evolve triggered" for x in r["projects"])


def test_conduct_skips_paused_project(turing_home, make_project, monkeypatch):
    p = make_project()
    turing_core.register(p["path"])
    turing_core.pause({"name": p["name"], "path": p["path"]})
    called = []
    monkeypatch.setattr(turing_core, "evolve", lambda e: called.append(e))
    monkeypatch.setattr(turing_core, "_newest_transcript_mtime", lambda path: time.time() + 1e6)
    turing_core.conduct(trigger_evolve=True)
    assert called == []                       # paused projects are never evolved


def test_conduct_disabled_fleet(turing_home, make_project):
    turing_core.register(make_project()["path"])
    turing_core.FLEET_DISABLED.touch()
    r = turing_core.conduct(trigger_evolve=True)
    assert r["disabled"] is True


def test_evolve_runs_project_script(turing_home, make_project):
    p = make_project()
    turing_core.evolve({"name": p["name"], "path": p["path"]})
    for _ in range(60):
        if p["marker"].exists():
            break
        time.sleep(0.05)
    assert p["marker"].exists(), "evolve() should launch the project's own evolve.sh"


def test_dispatch_project_spawns_headless_claude(turing_home, make_project, monkeypatch):
    """Phase 2: dispatch_project spawns the project's dispatcher HEADLESS via the claude CLI.
    We MOCK the spawn — never run a real claude — asserting the argv shape, cwd, and return."""
    p = make_project()
    captured = {}

    def _fake_popen(argv, cwd=None, **kw):
        captured["argv"] = argv
        captured["cwd"] = cwd
        return None

    monkeypatch.setattr(turing_core.subprocess, "Popen", _fake_popen)
    monkeypatch.setattr(turing_core.shutil, "which", lambda _b: "/usr/bin/claude")
    r = turing_core.dispatch_project({"name": p["name"], "path": p["path"]})
    assert r == {"dispatched": True, "project": p["name"]}
    assert captured["argv"][:2] == ["claude", "-p"]            # headless prompt invocation
    assert "--model" in captured["argv"] and "sonnet" in captured["argv"]
    assert captured["cwd"] == p["path"]                         # runs in the project


def test_dispatch_project_passes_daemon_settings_when_present(turing_home, make_project, monkeypatch):
    """If the project has the daemon's scoped permission settings, dispatch passes them through
    (same sandbox the curator daemon uses)."""
    p = make_project()
    dset = Path(p["path"]) / ".claude" / "daemon" / "daemon-settings.json"
    dset.parent.mkdir(parents=True, exist_ok=True)
    dset.write_text("{}\n", encoding="utf-8")
    captured = {}
    monkeypatch.setattr(turing_core.subprocess, "Popen",
                        lambda argv, cwd=None, **kw: captured.update(argv=argv) or None)
    monkeypatch.setattr(turing_core.shutil, "which", lambda _b: "/usr/bin/claude")
    turing_core.dispatch_project({"name": p["name"], "path": p["path"]})
    assert "--settings" in captured["argv"]
    assert str(dset) in captured["argv"]


def test_dispatch_project_requires_claude_cli(turing_home, make_project, monkeypatch):
    """No claude binary on PATH → a clear FileNotFoundError (gate), no spawn attempted."""
    p = make_project()
    monkeypatch.setattr(turing_core.shutil, "which", lambda _b: None)
    monkeypatch.setattr(turing_core.subprocess, "Popen",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not spawn")))
    with pytest.raises(FileNotFoundError):
        turing_core.dispatch_project({"name": p["name"], "path": p["path"]})


def test_dispatch_project_hard_gates_on_paused(turing_home, make_project, monkeypatch):
    """The .claude/daemon/DISABLED kill-switch is authoritative: a paused project never
    spawns a headless run, even via a direct dispatch_project() call."""
    p = make_project()
    monkeypatch.setattr(turing_core.shutil, "which", lambda _b: "/usr/bin/claude")
    monkeypatch.setattr(turing_core.subprocess, "Popen",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not spawn when paused")))
    turing_core.pause({"name": p["name"], "path": p["path"]})
    r = turing_core.dispatch_project({"name": p["name"], "path": p["path"]})
    assert r == {"dispatched": False, "project": p["name"], "reason": "paused"}


def test_conduct_dispatch_fires_for_unassigned_backlog(turing_home, make_project, monkeypatch):
    """conduct(dispatch=True) spawns the headless dispatcher for a project that has >=1
    unassigned Backlog task; the returned digest lists the dispatched project."""
    p = make_project(backlog=2, blocked=0)            # 2 Backlog rows, assignee @you (unassigned)
    turing_core.register(p["path"])
    called = []
    monkeypatch.setattr(turing_core, "dispatch_project",
                        lambda e: called.append(e["name"]) or {"dispatched": True, "project": e["name"]})
    r = turing_core.conduct(dispatch=True)
    assert called == [p["name"]]
    assert p["name"] in r["dispatched"]


def test_conduct_dispatch_skips_when_no_unassigned_backlog(turing_home, make_project, monkeypatch):
    """No unassigned Backlog task → no dispatch. dispatch=False is unchanged behaviour."""
    p = make_project(backlog=0, blocked=0)            # empty Backlog
    turing_core.register(p["path"])
    called = []
    monkeypatch.setattr(turing_core, "dispatch_project",
                        lambda e: called.append(e["name"]) or {"dispatched": True, "project": e["name"]})
    r = turing_core.conduct(dispatch=True)
    assert called == []
    assert r["dispatched"] == []


# --- GitHub PR <-> ISSUE linking (Phase 6) ----------------------------------

def _fake_gh(stdout, returncode=0, stderr=""):
    """A fake subprocess.run for the `gh pr list` call — returns a CompletedProcess. We MOCK
    gh exactly: a real `gh` is never invoked in unit tests."""
    import subprocess as _sp

    def _run(argv, cwd=None, **kw):
        return _sp.CompletedProcess(argv, returncode, stdout=stdout, stderr=stderr)
    return _run


def test_github_sync_links_and_moves_merged(turing_home, make_project, monkeypatch):
    """github_sync parses a canned `gh pr list` JSON, links PRs by their T-NNN refs into
    tasks/pr-links.jsonl, and moves a task to Done when its PR is MERGED. gh is fully mocked."""
    p = make_project(backlog=2, blocked=0)             # T-001, T-002 in Backlog
    e = {"name": p["name"], "path": p["path"]}
    prs = [
        {"number": 7, "title": "Fix T-001 in the parser", "url": "https://gh/pr/7",
         "state": "MERGED", "headRefName": "fix/parser", "body": "closes the issue"},
        {"number": 8, "title": "WIP dashboard", "url": "https://gh/pr/8",
         "state": "OPEN", "headRefName": "feat/T-002-dash", "body": ""},
        {"number": 9, "title": "no task ref here", "url": "https://gh/pr/9",
         "state": "OPEN", "headRefName": "chore/misc", "body": "nothing"},
    ]
    monkeypatch.setattr(turing_core.shutil, "which", lambda _b: "/usr/bin/gh")
    monkeypatch.setattr(turing_core.subprocess, "run", _fake_gh(json.dumps(prs)))
    r = turing_core.github_sync(e)
    assert r["linked"] == 2                             # PR#7→T-001, PR#8→T-002 (PR#9 unlinked)
    assert r["moved_to_done"] == ["T-001"]              # only the MERGED PR's task moved
    links = turing_core.task_prs(e)
    assert {(l["pr_number"], l["task"]) for l in links} == {(7, "T-001"), (8, "T-002")}
    tasks = {t["id"]: t["status"] for t in turing_core.task_list(e)}
    assert tasks["T-001"] == "Done"
    assert tasks["T-002"] == "Backlog"                  # OPEN PR never moves a task


def test_github_sync_requires_gh(turing_home, make_project, monkeypatch):
    """No gh binary on PATH → a clear FileNotFoundError (the gate), no subprocess attempted."""
    p = make_project()
    monkeypatch.setattr(turing_core.shutil, "which", lambda _b: None)
    monkeypatch.setattr(turing_core.subprocess, "run",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not call gh")))
    with pytest.raises(FileNotFoundError):
        turing_core.github_sync({"name": p["name"], "path": p["path"]})


def test_github_sync_nonzero_exit_raises(turing_home, make_project, monkeypatch):
    """A non-zero `gh pr list` (not a gh repo / not authed) raises with the stderr tail."""
    p = make_project()
    monkeypatch.setattr(turing_core.shutil, "which", lambda _b: "/usr/bin/gh")
    monkeypatch.setattr(turing_core.subprocess, "run",
                        _fake_gh("", returncode=1, stderr="not a git repository"))
    with pytest.raises(RuntimeError) as ex:
        turing_core.github_sync({"name": p["name"], "path": p["path"]})
    assert "not a git repository" in str(ex.value)


def test_github_sync_does_not_remove_already_done(turing_home, make_project, monkeypatch):
    """A task already in Done is NOT re-moved (no spurious transition) on a MERGED PR ref."""
    p = make_project(backlog=1, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    turing_core.task_move(e, "T-001", "Done")
    moves = []
    real_move = turing_core.task_move
    monkeypatch.setattr(turing_core, "task_move",
                        lambda en, tid, st: moves.append((tid, st)) or real_move(en, tid, st))
    prs = [{"number": 3, "title": "T-001 done already", "url": "https://gh/pr/3",
            "state": "MERGED", "headRefName": "fix/x", "body": ""}]
    monkeypatch.setattr(turing_core.shutil, "which", lambda _b: "/usr/bin/gh")
    monkeypatch.setattr(turing_core.subprocess, "run", _fake_gh(json.dumps(prs)))
    r = turing_core.github_sync(e)
    assert r["moved_to_done"] == []                     # already Done → not moved
    assert moves == []                                  # task_move never called
    assert turing_core.task_prs(e, "T-001")[0]["pr_number"] == 3


def test_task_prs_tolerant_when_missing(turing_home, make_project):
    """task_prs returns [] when there's no pr-links.jsonl (backward compatible)."""
    p = make_project()
    assert turing_core.task_prs({"name": p["name"], "path": p["path"]}) == []


# --- agent CHAT: a private, sandboxed 1:1 thread (Phase 3) -------------------

def _seed_agent(p, name="scout"):
    """Write a minimal agent .md so _validate_agent finds a real teammate."""
    f = Path(p["path"]) / ".claude" / "agents" / f"{name}.md"
    f.write_text(f"---\nname: {name}\n---\n# {name}\n\n## INVARIANTS (do not edit)\n- secret\n",
                 encoding="utf-8")
    return f


def test_chat_send_history_roundtrip_is_sandboxed(turing_home, make_project):
    """chat_send → chat_history round-trips, and chat is SANDBOXED: it never writes to the
    board or audit.jsonl (off-board by design). UTF-8 body survives."""
    p = make_project(backlog=1, blocked=0)
    _seed_agent(p, "scout")
    e = {"name": p["name"], "path": p["path"]}
    board_before = (Path(p["path"]) / "tasks" / "BOARD.md").read_text(encoding="utf-8")
    r1 = turing_core.chat_send(e, "scout", "hello there")
    r2 = turing_core.chat_send(e, "scout", "follow up → 日本語")
    assert r1["role"] == "user" and r1["agent"] == "scout"
    hist = turing_core.chat_history(e, "scout")
    assert [m["body"] for m in hist] == ["hello there", "follow up → 日本語"]
    # the chat store is file-native + per-agent
    assert (Path(p["path"]) / ".claude" / "memory" / "chats" / "scout.jsonl").exists()
    # SANDBOX: no board mutation, no audit write
    assert (Path(p["path"]) / "tasks" / "BOARD.md").read_text(encoding="utf-8") == board_before
    assert not (Path(p["path"]) / ".claude" / "memory" / "audit.jsonl").exists()
    assert r2["body"] == "follow up → 日本語"


def test_chat_history_missing_file_is_empty(turing_home, make_project):
    """A never-chatted agent → []; the agent must still be valid."""
    p = make_project()
    _seed_agent(p, "scout")
    assert turing_core.chat_history({"name": p["name"], "path": p["path"]}, "scout") == []


def test_chat_rejects_unknown_agent_and_path_traversal(turing_home, make_project):
    """Security: an agent that doesn't exist raises, and a path-traversal name is rejected
    BEFORE any path is built (never reads ../../etc/passwd)."""
    p = make_project()
    e = {"name": p["name"], "path": p["path"]}
    with pytest.raises(ValueError):
        turing_core.chat_send(e, "ghost", "hi")            # no such agent
    with pytest.raises(ValueError):
        turing_core.chat_send(e, "../../etc/passwd", "hi")  # traversal
    with pytest.raises(ValueError):
        turing_core.chat_history(e, "../../etc/passwd")
    with pytest.raises(ValueError):
        turing_core.chat_send(e, "..", "hi")


def test_chat_rejects_empty_body(turing_home, make_project):
    p = make_project()
    _seed_agent(p, "scout")
    with pytest.raises(ValueError):
        turing_core.chat_send({"name": p["name"], "path": p["path"]}, "scout", "   ")


def test_chat_reply_spawns_headless_claude(turing_home, make_project, monkeypatch):
    """chat_reply spawns the agent HEADLESS via the claude CLI. MOCK the spawn — never run a
    real claude — asserting the argv shape, cwd, and return. The INVARIANTS fence of the agent
    .md is stripped from the prompt (never surfaced)."""
    p = make_project()
    _seed_agent(p, "scout")
    e = {"name": p["name"], "path": p["path"]}
    turing_core.chat_send(e, "scout", "ping")
    captured = {}

    def _fake_popen(argv, cwd=None, **kw):
        captured["argv"] = argv
        captured["cwd"] = cwd
        return None

    monkeypatch.setattr(turing_core.subprocess, "Popen", _fake_popen)
    monkeypatch.setattr(turing_core.shutil, "which", lambda _b: "/usr/bin/claude")
    r = turing_core.chat_reply(e, "scout")
    assert r == {"replied": True, "agent": "scout"}
    assert captured["argv"][:2] == ["claude", "-p"]
    assert "--model" in captured["argv"] and "sonnet" in captured["argv"]
    assert captured["cwd"] == p["path"]
    assert "secret" not in captured["argv"][2]              # INVARIANTS body stripped


def test_chat_reply_requires_claude_cli(turing_home, make_project, monkeypatch):
    """No claude binary on PATH → FileNotFoundError, no spawn attempted."""
    p = make_project()
    _seed_agent(p, "scout")
    monkeypatch.setattr(turing_core.shutil, "which", lambda _b: None)
    monkeypatch.setattr(turing_core.subprocess, "Popen",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not spawn")))
    with pytest.raises(FileNotFoundError):
        turing_core.chat_reply({"name": p["name"], "path": p["path"]}, "scout")


def test_chat_reply_hard_gates_on_paused(turing_home, make_project, monkeypatch):
    """The kill-switch is authoritative: a paused project never spawns a headless reply."""
    p = make_project()
    _seed_agent(p, "scout")
    monkeypatch.setattr(turing_core.shutil, "which", lambda _b: "/usr/bin/claude")
    monkeypatch.setattr(turing_core.subprocess, "Popen",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not spawn when paused")))
    turing_core.pause({"name": p["name"], "path": p["path"]})
    r = turing_core.chat_reply({"name": p["name"], "path": p["path"]}, "scout")
    assert r == {"replied": False, "reason": "paused"}


# --- autopilots (Phase 4): cadence math, run history, firing, conduct hook -----

def _seed_autopilot(p, name="nightly", agent="scout", cadence="12h", enabled=True, mode=None):
    """Write a minimal autopilot definition into a TEMP project (never the real repo)."""
    d = Path(p["path"]) / "autopilots"
    d.mkdir(parents=True, exist_ok=True)
    head = [f"# Autopilot: {name}", f"enabled: {'true' if enabled else 'false'}",
            f"cadence: {cadence}", f"agent: {agent}"]
    if mode:
        head.append(f"mode: {mode}")
    (d / f"{name}.md").write_text("\n".join(head) + "\n---\nDo the {{date}} thing.\n",
                                  encoding="utf-8")
    return d / f"{name}.md"


def test_parse_cadence_units():
    assert turing_core._parse_cadence("30m") == 1800
    assert turing_core._parse_cadence("12h") == 12 * 3600
    assert turing_core._parse_cadence("7d") == 7 * 86400
    assert turing_core._parse_cadence("1w") == 604800
    assert turing_core._parse_cadence("") is None
    assert turing_core._parse_cadence("nonsense") is None


def test_autopilot_run_create_issue_adds_task_and_records(turing_home, make_project):
    p = make_project(backlog=0, blocked=0)
    _seed_autopilot(p, "nightly", agent="scout", mode="create_issue")
    e = {"name": p["name"], "path": p["path"]}
    rec = turing_core.autopilot_run(e, "nightly", source="manual")
    assert rec["status"] == "issue_created" and rec["mode"] == "create_issue"
    assert rec["source"] == "manual" and rec["autopilot"] == "nightly"
    # a board task was queued for the autopilot's agent
    tasks = turing_core.task_list(e)
    assert any(t["assignee"] == "scout" and t["status"] == "Assigned" for t in tasks)
    # and the run was recorded
    runs = turing_core.autopilot_runs(e, "nightly")
    assert len(runs) == 1 and runs[0]["status"] == "issue_created"


def test_autopilot_run_only_spawns_headless_and_records(turing_home, make_project, monkeypatch):
    """run_only mode spawns the agent headless (mocked Popen + which — never runs claude)
    and records a 'running' run; no board task is created."""
    p = make_project(backlog=0, blocked=0)
    _seed_autopilot(p, "sweep", agent="retrospective", mode="run_only")
    e = {"name": p["name"], "path": p["path"]}
    captured = {}
    monkeypatch.setattr(turing_core.subprocess, "Popen",
                        lambda argv, cwd=None, **k: captured.update(argv=argv, cwd=cwd) or None)
    monkeypatch.setattr(turing_core.shutil, "which", lambda _b: "/usr/bin/claude")
    rec = turing_core.autopilot_run(e, "sweep", source="manual")
    assert rec["status"] == "running" and rec["mode"] == "run_only"
    assert captured["argv"][:2] == ["claude", "-p"] and captured["cwd"] == p["path"]
    # no NEW board task in run_only (the seed board's Done row is untouched)
    assert all(t["assignee"] != "retrospective" for t in turing_core.task_list(e))
    assert len(turing_core.autopilot_runs(e, "sweep")) == 1


def test_autopilot_run_unknown_raises(turing_home, make_project):
    p = make_project(backlog=0, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    with pytest.raises(ValueError):
        turing_core.autopilot_run(e, "ghost", source="manual")


def test_autopilot_due_never_run_then_within_cadence(turing_home, make_project):
    p = make_project(backlog=0, blocked=0)
    _seed_autopilot(p, "nightly", cadence="12h", mode="create_issue")
    e = {"name": p["name"], "path": p["path"]}
    assert "nightly" in turing_core.autopilot_due(e)           # never-run → due
    turing_core.autopilot_run(e, "nightly", source="manual")   # just ran
    assert "nightly" not in turing_core.autopilot_due(e)       # within cadence → not due


def test_autopilot_due_elapsed_is_due(turing_home, make_project):
    p = make_project(backlog=0, blocked=0)
    _seed_autopilot(p, "nightly", cadence="30m", mode="create_issue")
    e = {"name": p["name"], "path": p["path"]}
    # write a run record stamped well in the past → cadence elapsed → due again
    runs = Path(p["path"]) / ".claude" / "memory" / "autopilot-runs.jsonl"
    runs.parent.mkdir(parents=True, exist_ok=True)
    old = (turing_core.datetime.datetime.now() - turing_core.datetime.timedelta(hours=2)).isoformat()
    runs.write_text(json.dumps({"ts": old, "autopilot": "nightly", "source": "schedule",
                                "mode": "create_issue", "status": "issue_created"}) + "\n",
                    encoding="utf-8")
    assert "nightly" in turing_core.autopilot_due(e)


def test_autopilot_due_disabled_never_due(turing_home, make_project):
    p = make_project(backlog=0, blocked=0)
    _seed_autopilot(p, "off", cadence="30m", enabled=False)
    e = {"name": p["name"], "path": p["path"]}
    assert "off" not in turing_core.autopilot_due(e)


def test_conduct_fires_due_autopilots(turing_home, make_project):
    p = make_project(backlog=0, blocked=0, profiled=True)
    _seed_autopilot(p, "nightly", agent="scout", cadence="12h", mode="create_issue")
    turing_core.register(p["path"])
    r = turing_core.conduct(autopilots=True)
    assert f"{p['name']}:nightly" in r["autopilots_fired"]
    # the create_issue autopilot queued a board task
    e = {"name": p["name"], "path": p["path"]}
    assert any(t["assignee"] == "scout" for t in turing_core.task_list(e))
    assert len(turing_core.autopilot_runs(e, "nightly")) == 1


def test_conduct_skips_autopilots_for_paused_project(turing_home, make_project):
    p = make_project(backlog=0, blocked=0)
    _seed_autopilot(p, "nightly", cadence="12h", mode="create_issue")
    turing_core.register(p["path"])
    turing_core.pause({"name": p["name"], "path": p["path"]})
    r = turing_core.conduct(autopilots=True)
    assert r["autopilots_fired"] == []                          # paused → never fired
    assert turing_core.autopilot_runs({"name": p["name"], "path": p["path"]}, "nightly") == []


def test_conduct_without_autopilots_flag_fires_nothing(turing_home, make_project):
    p = make_project(backlog=0, blocked=0)
    _seed_autopilot(p, "nightly", cadence="12h", mode="create_issue")
    turing_core.register(p["path"])
    r = turing_core.conduct()
    assert r["autopilots_fired"] == []


# --- inbox (Phase 5): the notification hub for @you ---------------------------

def test_task_assign_to_you_emits_inbox_item(turing_home, make_project):
    """Assigning a task to @you drops an action_required notification into the inbox."""
    p = make_project(backlog=1, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    turing_core.task_assign(e, "T-001", "@you")
    items = turing_core.inbox(e)
    assert len(items) == 1
    n = items[0]
    assert n["type"] == "assigned" and n["severity"] == "action_required"
    assert n["ref"] == "T-001" and "T-001" in n["title"] and n["read"] is False
    # assigning to a teammate (not @you) emits nothing
    turing_core.task_assign(e, "T-001", "scout")
    assert len(turing_core.inbox(e)) == 1


def test_task_comment_mentioning_you_emits_inbox_item(turing_home, make_project):
    """A comment that @mentions you (or 'you') is an attention notification."""
    p = make_project(backlog=1, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    turing_core.task_comment(e, "T-001", "scout looking into it", "scout")     # no mention → no notify
    turing_core.task_comment(e, "T-001", "@you can you review this?", "scout")  # mentions you → notify
    items = turing_core.inbox(e)
    assert len(items) == 1
    assert items[0]["type"] == "mention" and items[0]["severity"] == "attention"
    assert items[0]["ref"] == "T-001" and "scout" in items[0]["title"]


def test_inbox_mark_read_all_and_one(turing_home, make_project):
    """inbox() attaches read-state; mark_read('all') clears, mark_read([id]) clears just one.
    The event log stays append-only (read-state lives in inbox-read.json)."""
    p = make_project(backlog=2, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    turing_core.task_assign(e, "T-001", "@you")
    turing_core.task_assign(e, "T-002", "@you")
    items = turing_core.inbox(e)
    assert len(items) == 2 and all(not n["read"] for n in items)
    # mark just one
    one = items[0]["id"]
    res = turing_core.inbox_mark_read(e, [one])
    assert res["unread"] == 1
    after = {n["id"]: n["read"] for n in turing_core.inbox(e)}
    assert after[one] is True
    assert len(turing_core.inbox(e, unread_only=True)) == 1
    # mark all
    res = turing_core.inbox_mark_read(e, "all")
    assert res["unread"] == 0
    assert turing_core.inbox(e, unread_only=True) == []
    # the append-only log is untouched (2 lines), read-state is its own file
    log = (Path(p["path"]) / ".claude" / "memory" / "inbox.jsonl").read_text(encoding="utf-8")
    assert len([ln for ln in log.splitlines() if ln.strip()]) == 2
    assert (Path(p["path"]) / ".claude" / "memory" / "inbox-read.json").exists()


def test_inbox_emit_is_best_effort(turing_home, make_project, monkeypatch):
    """A broken inbox path must NEVER break the action that triggered the emit (_notify swallows
    its own IO errors). Point the inbox file UNDER a regular file so mkdir/open fails inside the
    best-effort try/except — task_assign must still drive the board."""
    p = make_project(backlog=1, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    blocker = Path(p["path"]) / ".claude" / "memory" / "blocker"
    blocker.write_text("not a dir")                                   # a file where a dir is needed
    monkeypatch.setattr(turing_core, "_inbox_path",
                        lambda entry: blocker / "inbox.jsonl")         # parent is a file → IO error
    r = turing_core.task_assign(e, "T-001", "@you")                   # the emit fails, swallowed
    assert r["status"] == "Assigned"
    assert turing_core.inbox(e) == []                                 # nothing was written


def test_app_model_totals_unread(turing_home, make_project):
    """totals.unread = unread inbox items across projects; per-project unread too."""
    p = make_project(backlog=2, blocked=0)
    turing_core.register(p["path"])
    e = {"name": p["name"], "path": p["path"]}
    turing_core.task_assign(e, "T-001", "@you")
    turing_core.task_assign(e, "T-002", "@you")
    m = turing_core.app_model()
    assert m["totals"]["unread"] == 2
    proj = next(x for x in m["projects"] if x["name"] == p["name"])
    assert proj["unread"] == 2
    turing_core.inbox_mark_read(e, "all")
    assert turing_core.app_model()["totals"]["unread"] == 0


# --- teammate profiles + skill auto-harvest (Phase 7: B-018 + B-019) ----------

def test_team_rolls_up_audit_into_done_open_last_active(turing_home, make_project):
    """team() folds audit.jsonl transitions into per-agent {tasks_done, open, last_active,
    recent}: tasks_done counts `to == Done` for that agent, open is the live board count of
    tasks assigned to it and not Done/Dropped, last_active is the newest transition ts."""
    p = make_project(backlog=0, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    # two open tasks currently assigned to scout on the board (task_add logs its own
    # transitions; we then overwrite the audit with a controlled set below).
    turing_core.task_add(e, "open one", assignee="scout")
    turing_core.task_add(e, "open two", assignee="scout")
    audit = Path(p["path"]) / ".claude" / "memory" / "audit.jsonl"
    audit.parent.mkdir(parents=True, exist_ok=True)
    audit.write_text("\n".join([
        json.dumps({"ts": "2026-06-20T09:00:00", "agent": "scout", "task": "T-001",
                    "action": "transition", "from": "Assigned", "to": "In Progress"}),
        json.dumps({"ts": "2026-06-21T09:00:00", "agent": "scout", "task": "T-001",
                    "action": "transition", "from": "In Progress", "to": "Done"}),
        json.dumps({"ts": "2026-06-22T10:00:00", "agent": "scout", "task": "T-002",
                    "action": "transition", "from": "Assigned", "to": "Done"}),
        json.dumps({"ts": "2026-06-19T08:00:00", "agent": "builder", "task": "T-003",
                    "action": "comment"}),   # non-transition is ignored
    ]) + "\n", encoding="utf-8")
    roster = turing_core.team(e)
    assert roster["scout"]["tasks_done"] == 2
    assert roster["scout"]["open"] == 2
    assert roster["scout"]["last_active"] == "2026-06-22T10:00:00"
    assert roster["scout"]["recent"][0]["to"] == "Done"   # newest first
    # builder had only a non-transition event → no tasks_done credited
    assert "builder" not in roster or roster["builder"]["tasks_done"] == 0


def test_team_tolerates_missing_audit(turing_home, make_project):
    """No audit.jsonl → team() returns the board-only profiles (or {} if no assignees)."""
    p = make_project(backlog=0, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    assert turing_core.team(e) == {}


def test_agent_profile_validates_and_rejects_traversal(turing_home, make_project):
    """agent_profile validates the agent name like chat: a real teammate only, and a path-
    traversal name is rejected before any path is built."""
    p = make_project(backlog=0, blocked=0)
    _seed_agent(p, "scout")
    e = {"name": p["name"], "path": p["path"]}
    prof = turing_core.agent_profile(e, "scout")
    assert prof == {"tasks_done": 0, "open": 0, "last_active": "", "recent": []}
    with pytest.raises(ValueError):
        turing_core.agent_profile(e, "ghost")
    with pytest.raises(ValueError):
        turing_core.agent_profile(e, "../../etc/passwd")


def test_app_model_attaches_agent_stats(turing_home, make_project):
    """app_model attaches a['stats'] = {done, open, last_active} per agent."""
    p = make_project(backlog=0, blocked=0)
    _seed_agent(p, "scout")
    turing_core.register(p["path"])
    e = {"name": p["name"], "path": p["path"]}
    t = turing_core.task_add(e, "do a thing", assignee="scout")
    turing_core.task_move(e, t["id"], "Done")
    m = turing_core.app_model()
    a = next(x for x in m["agents"] if x["name"] == "scout")
    assert a["stats"]["done"] == 1
    assert "open" in a["stats"] and "last_active" in a["stats"]


def test_harvest_skill_writes_starter_skill_under_project(turing_home, make_project):
    """harvest_skill on a Done task writes skills/<slug>/SKILL.md UNDER THE PROJECT with
    frontmatter (name=slug, description=title) + a comment-seeded body, and marks the task
    harvested with a comment."""
    p = make_project(backlog=1, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    # title with spaces/caps → kebab slug
    t = turing_core.task_add(e, "Cache The Results", assignee="@you")
    turing_core.task_comment(e, t["id"], "memoize per request", "scout")
    turing_core.task_move(e, t["id"], "Done")
    r = turing_core.harvest_skill(e, t["id"])
    assert r["skill"] == "cache-the-results"
    sk = Path(p["path"]) / "skills" / "cache-the-results" / "SKILL.md"
    assert sk.exists()
    text = sk.read_text(encoding="utf-8")
    assert "name: cache-the-results" in text
    assert "description: Cache The Results" in text
    assert "## When to use" in text and "## How" in text
    assert "memoize per request" in text             # comment-seeded body
    # the task is marked harvested via a comment (no chat, no board mutation beyond it)
    cmts = turing_core.task_comments(e, t["id"])
    assert any(c["body"] == "skill harvested: cache-the-results" for c in cmts)


def test_harvest_skill_refuses_non_done_task(turing_home, make_project):
    """A task that is not Done cannot be harvested (ValueError)."""
    p = make_project(backlog=1, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    with pytest.raises(ValueError):
        turing_core.harvest_skill(e, "T-001")        # T-001 is Backlog
    with pytest.raises(ValueError):
        turing_core.harvest_skill(e, "T-999")        # unknown task


def test_harvest_skill_refuses_overwriting_existing_skill(turing_home, make_project):
    """Refuse to overwrite an existing skills/<slug>/SKILL.md."""
    p = make_project(backlog=0, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    t = turing_core.task_add(e, "shared helper", assignee="@you")
    turing_core.task_move(e, t["id"], "Done")
    turing_core.harvest_skill(e, t["id"])
    t2 = turing_core.task_add(e, "shared helper", assignee="@you")   # same title → same slug
    turing_core.task_move(e, t2["id"], "Done")
    with pytest.raises(ValueError):
        turing_core.harvest_skill(e, t2["id"])


def test_harvest_skill_slug_cannot_escape_skills_dir(turing_home, make_project):
    """Security: a title like '../../x' cannot escape skills/ — the slug is sanitized to a safe
    token (ValueError if nothing safe remains, or a kebab token that stays inside skills/)."""
    p = make_project(backlog=0, blocked=0)
    e = {"name": p["name"], "path": p["path"]}
    t = turing_core.task_add(e, "../../x", assignee="@you")
    turing_core.task_move(e, t["id"], "Done")
    r = turing_core.harvest_skill(e, t["id"])
    assert r["skill"] == "x"                          # dots/slashes collapsed, no traversal
    written = Path(r["path"]).resolve()
    skills_root = (Path(p["path"]) / "skills").resolve()
    assert str(written).startswith(str(skills_root))  # stayed inside the project's skills/
    # a title with no safe chars at all → ValueError
    t2 = turing_core.task_add(e, "..//..", assignee="@you")
    turing_core.task_move(e, t2["id"], "Done")
    with pytest.raises(ValueError):
        turing_core.harvest_skill(e, t2["id"])
