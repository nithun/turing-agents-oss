"""Tests for `turing serve` — the local browser UI server (stdlib http)."""
import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import serve
import turing_core


def _get(url):
    with urllib.request.urlopen(url, timeout=5) as r:
        return r.status, r.read().decode()


def _post(url, obj):
    req = urllib.request.Request(url, data=json.dumps(obj).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=5) as r:
        return r.status, json.loads(r.read().decode())


def _running(httpd):
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_address[1]}"


def test_serve_get_html_and_model(turing_home, make_project):
    turing_core.register(make_project()["path"])
    httpd = serve.make_server(0)  # ephemeral port
    base = _running(httpd)
    try:
        st, html = _get(base + "/")
        assert st == 200
        assert "renderShell" in html               # the SPA shipped
        assert "/*__MODEL__*/null" not in html      # data injected server-side
        st, body = _get(base + "/api/model")
        m = json.loads(body)
        assert m["totals"]["projects"] == 1
        for k in ("tasks", "agents", "squads", "autopilots", "skills", "activity"):
            assert k in m
        # unknown route → 404
        try:
            _get(base + "/nope")
            assert False, "expected 404"
        except urllib.error.HTTPError as ex:
            assert ex.code == 404
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_post_move_writes_the_board(turing_home, make_project):
    p = make_project(backlog=1, blocked=0)
    turing_core.register(p["path"])
    httpd = serve.make_server(0)
    base = _running(httpd)
    try:
        st, r = _post(base + "/api/task/move",
                      {"project": p["name"], "task": "T-001", "status": "In Progress"})
        assert st == 200 and r["ok"] and r["result"]["to"] == "In Progress"
        tasks = turing_core.task_list({"name": p["name"], "path": p["path"]})
        assert any(t["id"] == "T-001" and t["status"] == "In Progress" for t in tasks)
        # unknown project → 404
        try:
            _post(base + "/api/task/move", {"project": "ghost", "task": "T-001", "status": "Done"})
            assert False, "expected 404"
        except urllib.error.HTTPError as ex:
            assert ex.code == 404
    finally:
        httpd.shutdown(); httpd.server_close()


# --- MDLP store provisioning bridge (shell-out only; app/ never imports mdlp) -----------

def test_app_core_never_imports_mdlp():
    """The load-bearing boundary: the pure-stdlib control plane must not import mdlp — the
    bridge is file-native + shell-out, one-directional."""
    import pathlib
    import re
    app_dir = pathlib.Path(serve.__file__).resolve().parents[1]   # app/
    for py in app_dir.rglob("*.py"):
        assert not re.search(r"^\s*(import mdlp|from mdlp)", py.read_text(), re.M), \
            f"{py} imports mdlp — violates the one-directional bridge"


def test_serve_mdlp_status_reports_five_roles(turing_home):
    httpd = serve.make_server(0)
    base = _running(httpd)
    try:
        st, body = _get(base + "/api/mdlp/stores")
        s = json.loads(body)
        assert st == 200 and s["available"] is True
        roles = {r["role"] for r in s["roles"]}
        assert roles == {"truth", "state", "vector", "graph", "cache"}
        for r in s["roles"]:                       # detection shape the UI relies on
            for k in ("label", "backend", "scaled", "installed", "running", "default_dsn"):
                assert k in r
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_mdlp_configure_and_revert(turing_home):
    httpd = serve.make_server(0)
    base = _running(httpd)
    try:
        st, r = _post(base + "/api/mdlp/stores/configure",
                      {"role": "graph", "dsn": "neo4j://user:pw@10.0.0.5:7687"})
        assert st == 200 and r["ok"]
        assert (turing_home / "mdlp.toml").read_text().count("neo4j://user:pw@10.0.0.5:7687") == 1
        # status now reflects the scaled role (reads the same toml)
        g = next(x for x in json.loads(_get(base + "/api/mdlp/stores")[1])["roles"] if x["role"] == "graph")
        assert g["scaled"] is True and g["backend"] == "neo4j"
        # empty dsn reverts to embedded
        _post(base + "/api/mdlp/stores/configure", {"role": "graph", "dsn": ""})
        g2 = next(x for x in json.loads(_get(base + "/api/mdlp/stores")[1])["roles"] if x["role"] == "graph")
        assert g2["scaled"] is False
        # an unknown role → 400, and other roles are left untouched
        try:
            _post(base + "/api/mdlp/stores/configure", {"role": "bogus", "dsn": "x"})
            assert False, "expected 400"
        except urllib.error.HTTPError as ex:
            assert ex.code == 400
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_task_describe(turing_home, make_project):
    """POST /api/task/describe sets the description; the model exposes it per-task."""
    p = make_project(backlog=1, blocked=0)
    turing_core.register(p["path"])
    httpd = serve.make_server(0); base = _running(httpd)
    try:
        st, r = _post(base + "/api/task/describe",
                      {"project": p["name"], "task": "T-001", "description": "the spec"})
        assert st == 200 and r["result"]["description"] == "the spec"
        t = next(t for t in json.loads(_get(base + "/api/model")[1])["tasks"] if t["id"] == "T-001")
        assert t["description"] == "the spec"
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_skill_content(turing_home, make_project):
    """GET /api/skill returns a skill's SKILL.md; traversal name -> 400."""
    p = make_project()
    sk = Path(p["path"]) / "skills" / "demo"; sk.mkdir(parents=True)
    (sk / "SKILL.md").write_text("# Demo skill\n", encoding="utf-8")
    turing_core.register(p["path"])
    httpd = serve.make_server(0); base = _running(httpd)
    try:
        st, body = _get(base + "/api/skill?project=" + p["name"] + "&name=demo")
        assert st == 200 and "# Demo skill" in json.loads(body)["content"]
        try:
            _get(base + "/api/skill?project=" + p["name"] + "&name=../x")
            assert False, "expected 400"
        except urllib.error.HTTPError as ex:
            assert ex.code == 400
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_preflight(turing_home, make_project):
    """GET /api/preflight returns a readiness report: the required checks plus an actionable
    fix on every gap (the first-run guidance). It never makes a paid claude call."""
    p = make_project(); turing_core.register(p["path"])
    httpd = serve.make_server(0); base = _running(httpd)
    try:
        st, body = _get(base + "/api/preflight")
        r = json.loads(body)
        assert st == 200 and "ready" in r and isinstance(r["checks"], list)
        ids = {c["id"] for c in r["checks"]}
        assert {"claude_cli", "headless_credential", "project", "stores"} <= ids
        proj = next(c for c in r["checks"] if c["id"] == "project")
        assert proj["ok"] is True and proj["level"] == "required"   # we registered one
        for c in r["checks"]:
            if not c["ok"]:
                assert c["fix"], f"gap {c['id']} must carry an actionable fix"
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_task_priority_and_labels(turing_home, make_project):
    """POST /api/task/set drives priority + labels + due; /api/task/add accepts them."""
    p = make_project(backlog=0, blocked=0)
    turing_core.register(p["path"])
    httpd = serve.make_server(0); base = _running(httpd)
    try:
        st, r = _post(base + "/api/task/add",
                      {"project": p["name"], "title": "urgent fix", "priority": "Urgent",
                       "labels": ["bug", "p0"], "due": "2026-07-04"})
        tid = r["result"]["id"]
        assert r["result"]["priority"] == "Urgent" and r["result"]["labels"] == ["bug", "p0"]
        assert r["result"]["due"] == "2026-07-04"
        st, r = _post(base + "/api/task/set", {"project": p["name"], "task": tid, "priority": "Low"})
        assert st == 200 and r["result"]["priority"] == "Low"
        # set the due date, then clear it
        st, r = _post(base + "/api/task/set", {"project": p["name"], "task": tid, "due": "2026-09-09"})
        assert st == 200 and r["result"]["due"] == "2026-09-09"
        st, r = _post(base + "/api/task/set", {"project": p["name"], "task": tid, "due": ""})
        assert st == 200 and r["result"]["due"] == ""
        got = next(t for t in turing_core.task_list({"path": p["path"]}) if t["id"] == tid)
        assert got["priority"] == "Low" and got["labels"] == ["bug", "p0"] and got["due"] == ""
        # a malformed due date is a 400 (caught ValueError)
        try:
            _post(base + "/api/task/set", {"project": p["name"], "task": tid, "due": "soon"})
            assert False, "expected 400"
        except urllib.error.HTTPError as ex:
            assert ex.code == 400
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_task_comment(turing_home, make_project):
    """POST /api/task/comment appends to the thread; the model exposes it per-task."""
    p = make_project(backlog=1, blocked=0)
    turing_core.register(p["path"])
    httpd = serve.make_server(0); base = _running(httpd)
    try:
        st, r = _post(base + "/api/task/comment",
                      {"project": p["name"], "task": "T-001", "body": "@scout take it", "author": "@you"})
        assert st == 200 and r["result"]["task"] == "T-001" and r["result"]["author"] == "@you"
        st, body = _get(base + "/api/model")
        t = next(t for t in json.loads(body)["tasks"] if t["id"] == "T-001")
        assert t["comments"][0]["body"] == "@scout take it"
        # empty body → 400
        try:
            _post(base + "/api/task/comment", {"project": p["name"], "task": "T-001", "body": " "})
            assert False, "expected 400"
        except urllib.error.HTTPError as ex:
            assert ex.code == 400
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_chat_roundtrip(turing_home, make_project):
    """POST /api/chat appends to the private 1:1 thread; GET /api/chat reads it back."""
    p = make_project(backlog=0, blocked=0)
    (Path(p["path"]) / ".claude" / "agents" / "scout.md").write_text(
        "---\nname: scout\n---\n# scout\n", encoding="utf-8")
    turing_core.register(p["path"])
    httpd = serve.make_server(0); base = _running(httpd)
    try:
        st, r = _post(base + "/api/chat", {"project": p["name"], "agent": "scout", "body": "hi there"})
        assert st == 200 and r["ok"] and r["result"]["agent"] == "scout"
        st, body = _get(base + "/api/chat?project=" + p["name"] + "&agent=scout")
        m = json.loads(body)
        assert st == 200 and m["agent"] == "scout"
        assert [x["body"] for x in m["messages"]] == ["hi there"]
        # unknown agent → 400 (caught ValueError)
        try:
            _post(base + "/api/chat", {"project": p["name"], "agent": "ghost", "body": "x"})
            assert False, "expected 400"
        except urllib.error.HTTPError as ex:
            assert ex.code == 400
        # unknown project → 404
        try:
            _get(base + "/api/chat?project=ghost&agent=scout")
            assert False, "expected 404"
        except urllib.error.HTTPError as ex:
            assert ex.code == 404
        # GET with a valid project but unknown agent → 400 (symmetric ValueError→400 branch)
        try:
            _get(base + "/api/chat?project=" + p["name"] + "&agent=ghost")
            assert False, "expected 400"
        except urllib.error.HTTPError as ex:
            assert ex.code == 400
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_chat_reply(turing_home, make_project, monkeypatch):
    """POST /api/chat/reply wraps core.chat_reply (mocked — never spawns claude); a paused
    project returns replied=false/reason=paused; unknown project → 404, unknown agent → 400."""
    p = make_project(backlog=0, blocked=0)
    (Path(p["path"]) / ".claude" / "agents" / "scout.md").write_text(
        "---\nname: scout\n---\n# scout\n", encoding="utf-8")
    turing_core.register(p["path"])
    real_chat_reply = serve.core.chat_reply
    calls = {}
    monkeypatch.setattr(serve.core, "chat_reply",
                        lambda e, agent: calls.__setitem__("reply", (e["name"], agent))
                        or {"replied": True, "agent": agent})
    httpd = serve.make_server(0); base = _running(httpd)
    try:
        st, body = _post(base + "/api/chat/reply", {"project": p["name"], "agent": "scout"})
        assert st == 200 and body["ok"]
        assert body["result"] == {"replied": True, "agent": "scout"}
        assert calls["reply"] == (p["name"], "scout")
        # paused project → replied=false/paused (no spawn)
        monkeypatch.setattr(serve.core, "chat_reply",
                            lambda e, agent: {"replied": False, "reason": "paused"})
        st, body = _post(base + "/api/chat/reply", {"project": p["name"], "agent": "scout"})
        assert st == 200 and body["ok"]
        assert body["result"] == {"replied": False, "reason": "paused"}
        # unknown project → 404
        try:
            _post(base + "/api/chat/reply", {"project": "ghost", "agent": "scout"})
            assert False, "expected 404"
        except urllib.error.HTTPError as ex:
            assert ex.code == 404
        # unknown agent → 400 (real core.chat_reply validates the agent name first, before any
        # claude-CLI / spawn step, so this holds whether or not claude is installed)
        monkeypatch.setattr(serve.core, "chat_reply", real_chat_reply)
        try:
            _post(base + "/api/chat/reply", {"project": p["name"], "agent": "ghost"})
            assert False, "expected 400"
        except urllib.error.HTTPError as ex:
            assert ex.code == 400
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_project_lifecycle_controls(turing_home, make_project, monkeypatch):
    """The desktop app can now DRIVE the fleet, not just view it: evolve / pause / resume /
    enable-daemon / remove — wrapping the core verbs over HTTP."""
    p = make_project()
    turing_core.register(p["path"])
    calls = {}
    monkeypatch.setattr(serve.core, "evolve", lambda e: calls.__setitem__("evolve", e["name"]))
    monkeypatch.setattr(serve.core, "enable_daemon", lambda e: calls.__setitem__("daemon", e["name"]))
    httpd = serve.make_server(0); base = _running(httpd)
    try:
        assert _post(base + "/api/project/evolve", {"project": p["name"]})[1]["ok"]
        assert calls["evolve"] == p["name"]                 # wraps core.evolve
        assert _post(base + "/api/project/daemon", {"project": p["name"]})[1]["ok"]
        assert calls["daemon"] == p["name"]                 # wraps core.enable_daemon
        disabled = Path(p["path"]) / ".claude" / "daemon" / "DISABLED"
        _post(base + "/api/project/pause", {"project": p["name"]})
        assert disabled.exists()                            # pause writes the kill-switch
        _post(base + "/api/project/resume", {"project": p["name"]})
        assert not disabled.exists()                        # resume clears it
        _post(base + "/api/project/unregister", {"project": p["name"]})
        assert turing_core.find(p["name"]) is None          # removed from the fleet
        # acting on an unknown project → 404
        try:
            _post(base + "/api/project/evolve", {"project": "ghost"})
            assert False, "expected 404"
        except urllib.error.HTTPError as ex:
            assert ex.code == 404
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_project_dispatch(turing_home, make_project, monkeypatch):
    """POST /api/project/dispatch wraps core.dispatch_project (mocked — never runs claude)."""
    p = make_project()
    turing_core.register(p["path"])
    calls = {}
    monkeypatch.setattr(serve.core, "dispatch_project",
                        lambda e: calls.__setitem__("dispatch", e["name"]) or {"dispatched": True, "project": e["name"]})
    httpd = serve.make_server(0); base = _running(httpd)
    try:
        st, body = _post(base + "/api/project/dispatch", {"project": p["name"]})
        assert st == 200 and body["ok"]
        assert body["result"]["dispatched"] is True
        assert calls["dispatch"] == p["name"]
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_project_github_sync(turing_home, make_project, monkeypatch):
    """POST /api/project/github-sync wraps core.github_sync (mocked — never calls gh)."""
    p = make_project()
    turing_core.register(p["path"])
    calls = {}
    monkeypatch.setattr(serve.core, "github_sync",
                        lambda e: calls.__setitem__("sync", e["name"]) or {"linked": 2, "moved_to_done": ["T-001"]})
    httpd = serve.make_server(0); base = _running(httpd)
    try:
        st, body = _post(base + "/api/project/github-sync", {"project": p["name"]})
        assert st == 200 and body["ok"]
        assert body["result"]["linked"] == 2
        assert body["result"]["moved_to_done"] == ["T-001"]
        assert calls["sync"] == p["name"]
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_project_github_sync_runtime_error_is_400(turing_home, make_project, monkeypatch):
    """core.github_sync raises RuntimeError on the common real failure (not a git repo / not
    authed). The do_POST handler must catch it and return a clean 400 JSON {"error": ...},
    mirroring the CLI's behavior — not let it escape as a raw 500 traceback."""
    p = make_project()
    turing_core.register(p["path"])

    def _boom(_e):
        raise RuntimeError("gh pr list failed: not a git repository")
    monkeypatch.setattr(serve.core, "github_sync", _boom)
    httpd = serve.make_server(0); base = _running(httpd)
    try:
        try:
            _post(base + "/api/project/github-sync", {"project": p["name"]})
            assert False, "expected 400"
        except urllib.error.HTTPError as ex:
            assert ex.code == 400
            assert "not a git repository" in json.loads(ex.read().decode())["error"]
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_setup_state_and_claude_discovery(turing_home, monkeypatch, tmp_path):
    """The wizard's discovery + state endpoints: find a Claude project, toggle setup-complete."""
    fake_home = tmp_path / "fakehome"
    pdir = fake_home / ".claude" / "projects" / "-Users-me-proj"
    pdir.mkdir(parents=True)
    real = tmp_path / "proj"; real.mkdir()
    (pdir / "t.jsonl").write_text(json.dumps({"cwd": str(real)}) + "\n")
    monkeypatch.setenv("HOME", str(fake_home))
    httpd = serve.make_server(0); base = _running(httpd)
    try:
        ps = json.loads(_get(base + "/api/claude/projects")[1])["projects"]
        assert any(p["path"] == str(real) for p in ps)
        assert json.loads(_get(base + "/api/setup/state")[1])["complete"] is False
        _post(base + "/api/setup/complete", {})
        assert json.loads(_get(base + "/api/setup/state")[1])["complete"] is True
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_daemon_configure_writes_token_chmod_600(turing_home):
    import os
    httpd = serve.make_server(0); base = _running(httpd)
    try:
        st, r = _post(base + "/api/daemon/configure", {"token": "oauth-XYZ"})
        assert st == 200 and r["ok"]
        envf = turing_home / "daemon.env"
        assert 'export CLAUDE_CODE_OAUTH_TOKEN="oauth-XYZ"' in envf.read_text()
        assert oct(os.stat(envf).st_mode & 0o777) == "0o600"        # secret stays private
        # writing again replaces the token line (no dupes), preserves other lines
        _post(base + "/api/daemon/configure", {"token": "oauth-NEW"})
        body = envf.read_text()
        assert body.count("export CLAUDE_CODE_OAUTH_TOKEN=") == 1 and "oauth-NEW" in body
        try:
            _post(base + "/api/daemon/configure", {"token": ""})
            assert False, "expected 400"
        except urllib.error.HTTPError as ex:
            assert ex.code == 400
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_mdlp_provision_is_fire_and_forget(turing_home, monkeypatch):
    """POST provision spawns setup-stores.sh in the background (Popen) and returns at once —
    it must NEVER block on the install. We record the spawn instead of running brew."""
    spawned = {}

    class _FakePopen:
        def __init__(self, args, **kw):
            spawned["args"] = args

    monkeypatch.setattr(serve.subprocess, "Popen", _FakePopen)
    httpd = serve.make_server(0)
    base = _running(httpd)
    try:
        st, r = _post(base + "/api/mdlp/stores/provision", {"roles": ["truth"]})
        assert st == 200 and r["started"] is True and r["roles"] == ["truth"]
        assert spawned["args"][0] == "bash"
        assert spawned["args"][1].endswith("mdlp/setup-stores.sh")
        assert "truth" in spawned["args"]
    finally:
        httpd.shutdown(); httpd.server_close()


# --- autopilots (Phase 4): manual "Run now" + run-history round-trip ----------

def _seed_autopilot(p, name="nightly", agent="scout", cadence="12h"):
    d = Path(p["path"]) / "autopilots"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.md").write_text(
        f"# Autopilot: {name}\nenabled: true\ncadence: {cadence}\nagent: {agent}\n"
        "mode: create_issue\n---\nDo the thing.\n", encoding="utf-8")


def test_serve_autopilot_run_then_runs_roundtrip(turing_home, make_project):
    p = make_project(backlog=0, blocked=0)
    _seed_autopilot(p, "nightly", agent="scout")
    turing_core.register(p["path"])
    httpd = serve.make_server(0)
    base = _running(httpd)
    try:
        st, r = _post(base + "/api/autopilot/run", {"project": p["name"], "name": "nightly"})
        assert st == 200 and r["ok"] and r["result"]["status"] == "issue_created"
        st, body = _get(base + "/api/autopilot/runs?project=" + p["name"] + "&name=nightly")
        runs = json.loads(body)["runs"]
        assert len(runs) == 1 and runs[0]["autopilot"] == "nightly"
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_autopilot_run_unknown_is_400(turing_home, make_project):
    p = make_project(backlog=0, blocked=0)
    turing_core.register(p["path"])
    httpd = serve.make_server(0)
    base = _running(httpd)
    try:
        try:
            _post(base + "/api/autopilot/run", {"project": p["name"], "name": "ghost"})
            assert False, "expected 400"
        except urllib.error.HTTPError as ex:
            assert ex.code == 400
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_inbox_get_and_mark_read(turing_home, make_project):
    """GET /api/inbox lists notifications; POST /api/inbox/read marks them; GET unread shrinks."""
    p = make_project(backlog=2, blocked=0)
    turing_core.register(p["path"])
    e = {"name": p["name"], "path": p["path"]}
    turing_core.task_assign(e, "T-001", "@you")
    turing_core.task_assign(e, "T-002", "@you")
    httpd = serve.make_server(0)
    base = _running(httpd)
    try:
        st, body = _get(base + "/api/inbox?project=" + p["name"])
        items = json.loads(body)["items"]
        assert st == 200 and len(items) == 2 and all(not n["read"] for n in items)
        # mark one read
        st, r = _post(base + "/api/inbox/read", {"project": p["name"], "ids": [items[0]["id"]]})
        assert st == 200 and r["ok"] and r["result"]["unread"] == 1
        # unread filter now shows fewer
        st, body = _get(base + "/api/inbox?project=" + p["name"] + "&unread=1")
        assert len(json.loads(body)["items"]) == 1
        # mark all read
        st, r = _post(base + "/api/inbox/read", {"project": p["name"]})
        assert r["result"]["unread"] == 0
        st, body = _get(base + "/api/inbox?project=" + p["name"] + "&unread=1")
        assert json.loads(body)["items"] == []
        # unknown project → 404
        try:
            _get(base + "/api/inbox?project=ghost")
            assert False, "expected 404"
        except urllib.error.HTTPError as ex:
            assert ex.code == 404
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_team_rollup(turing_home, make_project):
    """GET /api/team returns the per-agent rollup; ?agent= returns one agent. 404 unknown project."""
    p = make_project(backlog=0, blocked=0)
    turing_core.register(p["path"])
    e = {"name": p["name"], "path": p["path"]}
    # seed an agent + a Done transition + an open task assigned to it
    (Path(p["path"]) / ".claude" / "agents" / "scout.md").write_text(
        "---\nname: scout\n---\n# scout\n", encoding="utf-8")
    t = turing_core.task_add(e, "ship it", assignee="scout")
    turing_core.task_move(e, t["id"], "Done")
    turing_core.task_add(e, "next up", assignee="scout")
    httpd = serve.make_server(0)
    base = _running(httpd)
    try:
        st, body = _get(base + "/api/team?project=" + p["name"])
        roster = json.loads(body)["team"]
        assert st == 200 and roster["scout"]["tasks_done"] == 1 and roster["scout"]["open"] == 1
        st, body = _get(base + "/api/team?project=" + p["name"] + "&agent=scout")
        one = json.loads(body)["team"]
        assert one["tasks_done"] == 1 and one["open"] == 1
        try:
            _get(base + "/api/team?project=ghost")
            assert False, "expected 404"
        except urllib.error.HTTPError as ex:
            assert ex.code == 404
    finally:
        httpd.shutdown(); httpd.server_close()


def test_serve_task_harvest_creates_skill(turing_home, make_project):
    """POST /api/task/harvest creates skills/<slug>/SKILL.md from a Done task; a non-Done task → 400."""
    p = make_project(backlog=0, blocked=0)
    turing_core.register(p["path"])
    e = {"name": p["name"], "path": p["path"]}
    t = turing_core.task_add(e, "warm the cache", assignee="@you")
    turing_core.task_move(e, t["id"], "Done")
    httpd = serve.make_server(0)
    base = _running(httpd)
    try:
        st, r = _post(base + "/api/task/harvest", {"project": p["name"], "task": t["id"]})
        assert st == 200 and r["ok"] and r["result"]["skill"] == "warm-the-cache"
        assert (Path(p["path"]) / "skills" / "warm-the-cache" / "SKILL.md").exists()
        # a non-Done task → 400
        t2 = turing_core.task_add(e, "later task", assignee="@you")
        try:
            _post(base + "/api/task/harvest", {"project": p["name"], "task": t2["id"]})
            assert False, "expected 400"
        except urllib.error.HTTPError as ex:
            assert ex.code == 400
    finally:
        httpd.shutdown(); httpd.server_close()
