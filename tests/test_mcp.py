"""Tests for the MCP server surface (the Claude Cowork extension)."""
import json
import os
import subprocess
import sys
from pathlib import Path

import turing_core
import turing_mcp

MCP_PATH = Path(__file__).resolve().parents[1] / "app" / "mcp" / "turing_mcp.py"


def test_initialize_echoes_protocol_and_server():
    resp = turing_mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                              "params": {"protocolVersion": "2024-11-05"}})
    assert resp["result"]["protocolVersion"] == "2024-11-05"
    assert resp["result"]["serverInfo"]["name"] == "turing-agents"
    assert "tools" in resp["result"]["capabilities"]
    assert "resources" in resp["result"]["capabilities"]  # serves the MCP App UI


def test_tools_list_complete():
    resp = turing_mcp.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = [t["name"] for t in resp["result"]["tools"]]
    assert len(names) == 24
    for expected in ("turing_list", "turing_status", "turing_register", "turing_evolve",
                     "turing_pause", "turing_resume", "turing_dashboard", "turing_dispatch",
                     "turing_github_sync",
                     "turing_conduct", "turing_autopilot_run", "turing_task_list", "turing_task_add",
                     "turing_task_move", "turing_task_assign", "turing_task_set",
                     "turing_task_comment", "turing_task_harvest", "turing_team",
                     "turing_chat", "turing_chat_reply", "turing_inbox",
                     "turing_ui"):
        assert expected in names
    # the UI tool declares its app resource so the host knows to render a panel
    ui = next(t for t in resp["result"]["tools"] if t["name"] == "turing_ui")
    assert ui["_meta"]["ui"]["resourceUri"] == turing_core.APP_RESOURCE_URI


def test_notification_gets_no_response():
    assert turing_mcp.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None


def test_unknown_method_is_jsonrpc_error():
    resp = turing_mcp.handle({"jsonrpc": "2.0", "id": 9, "method": "does/not/exist"})
    assert resp["error"]["code"] == -32601


def test_ping():
    resp = turing_mcp.handle({"jsonrpc": "2.0", "id": 3, "method": "ping"})
    assert resp["result"] == {}


def _call(name, args=None, rid=5):
    return turing_mcp.handle({"jsonrpc": "2.0", "id": rid, "method": "tools/call",
                              "params": {"name": name, "arguments": args or {}}})


def test_tools_call_register_then_list(turing_home, make_project):
    p = make_project()
    r = _call("turing_register", {"path": p["path"]})
    assert "egistered" in r["result"]["content"][0]["text"]
    r = _call("turing_list")
    assert p["name"] in r["result"]["content"][0]["text"]


def test_tools_call_conduct(turing_home, make_project):
    turing_mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                       "params": {"name": "turing_register", "arguments": {"path": make_project()["path"]}}})
    r = _call("turing_conduct", {"evolve": False})
    assert "Fleet tick" in r["result"]["content"][0]["text"]


def test_turing_dispatch_tool(turing_home, make_project, monkeypatch):
    """turing_dispatch spawns the headless dispatcher via core (mocked — never runs claude)."""
    p = make_project()
    turing_mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                       "params": {"name": "turing_register", "arguments": {"path": p["path"]}}})
    calls = {}
    monkeypatch.setattr(turing_mcp.core, "dispatch_project",
                        lambda e: calls.__setitem__("p", e["name"]) or {"dispatched": True, "project": e["name"]})
    r = _call("turing_dispatch", {"name": p["name"]})
    assert "Dispatch triggered" in r["result"]["content"][0]["text"]
    assert calls["p"] == p["name"]


def test_turing_github_sync_tool(turing_home, make_project, monkeypatch):
    """turing_github_sync links PRs via core (mocked — never calls gh); confirms the summary."""
    p = make_project()
    turing_mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                       "params": {"name": "turing_register", "arguments": {"path": p["path"]}}})
    calls = {}
    monkeypatch.setattr(turing_mcp.core, "github_sync",
                        lambda e: calls.__setitem__("p", e["name"]) or {"linked": 3, "moved_to_done": ["T-001"]})
    r = _call("turing_github_sync", {"name": p["name"]})
    text = r["result"]["content"][0]["text"]
    assert "linked 3" in text and "moved 1 to Done" in text and "T-001" in text
    assert calls["p"] == p["name"]


def test_tools_call_unknown_tool_is_error():
    r = _call("turing_bogus")
    assert r["result"].get("isError") is True


def test_turing_autopilot_run_tool(turing_home, make_project):
    """turing_autopilot_run fires an autopilot (create_issue mode → queues a board task)."""
    p = make_project(backlog=0, blocked=0)
    (Path(p["path"]) / "autopilots").mkdir(parents=True)
    (Path(p["path"]) / "autopilots" / "nightly.md").write_text(
        "# Autopilot: nightly\nenabled: true\ncadence: 12h\nagent: scout\nmode: create_issue\n"
        "---\nDo the thing.\n", encoding="utf-8")
    turing_core.register(p["path"])
    r = _call("turing_autopilot_run", {"project": p["name"], "name": "nightly"})
    txt = r["result"]["content"][0]["text"]
    assert "Autopilot nightly" in txt and "issue_created" in txt
    assert len(turing_core.autopilot_runs({"name": p["name"], "path": p["path"]}, "nightly")) == 1


# --- task tools through the MCP layer (B-012 coverage) ----------------------

def test_task_tools_via_mcp(turing_home, make_project):
    p = make_project(backlog=0, blocked=0)
    turing_core.register(p["path"])
    proj = p["name"]
    add = _call("turing_task_add", {"project": proj, "title": "do X", "assignee": "scout"})
    assert "Added" in add["result"]["content"][0]["text"]
    lst = _call("turing_task_list", {"project": proj})
    assert "do X" in lst["result"]["content"][0]["text"]
    tid = turing_core.task_list({"name": proj, "path": p["path"]})[0]["id"]
    mv = _call("turing_task_move", {"project": proj, "task": tid, "status": "Done"})
    assert "Done" in mv["result"]["content"][0]["text"]
    asg = _call("turing_task_assign", {"project": proj, "task": tid, "assignee": "agent-smith"})
    assert "agent-smith" in asg["result"]["content"][0]["text"]


def test_task_comment_via_mcp(turing_home, make_project):
    p = make_project(backlog=1, blocked=0)
    turing_core.register(p["path"])
    proj = p["name"]
    r = _call("turing_task_comment",
              {"project": proj, "task": "T-001", "body": "@scout please take this", "author": "@you"})
    assert "Commented on T-001" in r["result"]["content"][0]["text"]
    cmts = turing_core.task_comments({"name": proj, "path": p["path"]}, "T-001")
    assert len(cmts) == 1 and cmts[0]["body"] == "@scout please take this"


def test_inbox_via_mcp(turing_home, make_project):
    """turing_inbox lists the UNREAD notifications targeting @you (assigning a task emits one)."""
    p = make_project(backlog=1, blocked=0)
    turing_core.register(p["path"])
    proj = p["name"]
    # empty inbox first
    r = _call("turing_inbox", {"project": proj})
    assert "empty" in r["result"]["content"][0]["text"].lower()
    # assigning to @you emits an action_required notification
    turing_core.task_assign({"name": proj, "path": p["path"]}, "T-001", "@you")
    r = _call("turing_inbox", {"project": proj})
    txt = r["result"]["content"][0]["text"]
    assert "action_required" in txt and "T-001" in txt
    # unknown project
    assert "not found" in _call("turing_inbox", {"project": "ghost"})["result"]["content"][0]["text"].lower()


def test_chat_via_mcp(turing_home, make_project):
    """turing_chat sends a message into the private 1:1 thread (sandboxed — not the board)."""
    p = make_project(backlog=0, blocked=0)
    (Path(p["path"]) / ".claude" / "agents" / "scout.md").write_text(
        "---\nname: scout\n---\n# scout\n", encoding="utf-8")
    turing_core.register(p["path"])
    proj = p["name"]
    r = _call("turing_chat", {"project": proj, "agent": "scout", "body": "hey scout"})
    assert "Sent to scout" in r["result"]["content"][0]["text"]
    hist = turing_core.chat_history({"name": proj, "path": p["path"]}, "scout")
    assert len(hist) == 1 and hist[0]["body"] == "hey scout"
    # no board / audit write (sandboxed)
    assert not (Path(p["path"]) / ".claude" / "memory" / "audit.jsonl").exists()


def test_chat_reply_via_mcp(turing_home, make_project, monkeypatch):
    """turing_chat_reply spawns the agent headless to reply (core.chat_reply mocked — no claude);
    a paused project surfaces the replied=false/reason text; unknown project is reported."""
    p = make_project(backlog=0, blocked=0)
    (Path(p["path"]) / ".claude" / "agents" / "scout.md").write_text(
        "---\nname: scout\n---\n# scout\n", encoding="utf-8")
    turing_core.register(p["path"])
    proj = p["name"]
    monkeypatch.setattr(turing_core, "chat_reply",
                        lambda e, agent: {"replied": True, "agent": agent})
    r = _call("turing_chat_reply", {"project": proj, "agent": "scout"})
    assert "scout is replying" in r["result"]["content"][0]["text"]
    # paused → surfaces the reason, not a spawn
    monkeypatch.setattr(turing_core, "chat_reply",
                        lambda e, agent: {"replied": False, "reason": "paused"})
    r = _call("turing_chat_reply", {"project": proj, "agent": "scout"})
    assert "paused" in r["result"]["content"][0]["text"]
    # unknown project
    r = _call("turing_chat_reply", {"project": "ghost", "agent": "scout"})
    assert "not found" in r["result"]["content"][0]["text"].lower()


def test_task_due_via_mcp(turing_home, make_project):
    """turing_task_add accepts a due date and turing_task_set updates/clears it."""
    p = make_project(backlog=0, blocked=0)
    turing_core.register(p["path"])
    proj = p["name"]
    add = _call("turing_task_add", {"project": proj, "title": "ship", "due": "2026-07-01"})
    assert "due 2026-07-01" in add["result"]["content"][0]["text"]
    tid = turing_core.task_list({"name": proj, "path": p["path"]})[0]["id"]
    st = _call("turing_task_set", {"project": proj, "task": tid, "due": "2026-08-08"})
    assert "due=2026-08-08" in st["result"]["content"][0]["text"]
    got = turing_core.task_list({"name": proj, "path": p["path"]})[0]
    assert got["due"] == "2026-08-08"


def test_task_tool_unknown_project(turing_home):
    r = _call("turing_task_list", {"project": "ghost"})
    assert "not found" in r["result"]["content"][0]["text"].lower()


def test_dashboard_tool(turing_home, make_project):
    turing_core.register(make_project()["path"])
    r = _call("turing_dashboard")
    assert "Dashboard written" in r["result"]["content"][0]["text"]


# --- the main() stdin loop (subprocess) -------------------------------------

def test_main_stdin_loop(tmp_path):
    env = {**os.environ, "TURING_HOME": str(tmp_path / "h")}
    msgs = [
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                    "params": {"protocolVersion": "2024-11-05"}}),
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),  # no response
        "",                # blank line — skipped
        "not valid json",  # malformed — skipped, must not crash
        json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
    ]
    r = subprocess.run([sys.executable, str(MCP_PATH)], input="\n".join(msgs) + "\n",
                       capture_output=True, text=True, env=env)
    assert r.returncode == 0
    objs = [json.loads(l) for l in r.stdout.splitlines() if l.strip()]
    assert {o.get("id") for o in objs} == {1, 2}   # only the two requests got responses
    assert len(objs) == 2                            # notification/blank/malformed → silent


def test_main_in_process_for_coverage(turing_home, make_project, monkeypatch, capsys):
    import io
    path = make_project()["path"]
    msgs = [
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
        "",
        "{bad json",
        json.dumps({"jsonrpc": "2.0", "id": 2, "method": "ping"}),
        json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/list"}),
        json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                    "params": {"name": "turing_register", "arguments": {"path": path}}}),
        json.dumps({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                    "params": {"name": "turing_list", "arguments": {}}}),
        json.dumps({"jsonrpc": "2.0", "id": 6, "method": "tools/call",
                    "params": {"name": "turing_bogus", "arguments": {}}}),
        json.dumps({"jsonrpc": "2.0", "id": 7, "method": "no/such/method"}),
    ]
    monkeypatch.setattr(sys, "stdin", io.StringIO("\n".join(msgs) + "\n"))
    turing_mcp.main()
    ids = {json.loads(l).get("id") for l in capsys.readouterr().out.splitlines() if l.strip()}
    assert {1, 2, 3, 4, 5, 6, 7} <= ids


def test_remaining_tool_branches(turing_home, make_project):
    p = make_project()
    turing_core.register(p["path"])
    proj = p["name"]
    assert "daemon" in _call("turing_status", {"name": proj})["result"]["content"][0]["text"]
    assert "Paused" in _call("turing_pause", {"name": proj})["result"]["content"][0]["text"]
    assert "Resumed" in _call("turing_resume", {"name": proj})["result"]["content"][0]["text"]
    assert "triggered" in _call("turing_evolve", {"name": proj})["result"]["content"][0]["text"]
    assert "Unregistered" in _call("turing_unregister", {"name": proj})["result"]["content"][0]["text"]
    # not-found branches
    assert "Not found" in _call("turing_evolve", {"name": "ghost"})["result"]["content"][0]["text"]
    assert "Not found" in _call("turing_unregister", {"name": "ghost"})["result"]["content"][0]["text"]


# --- the interactive UI panel (MCP App) -------------------------------------

def test_resources_expose_ui_app(turing_home, make_project):
    p = make_project(backlog=0, blocked=0)
    turing_core.register(p["path"])
    turing_core.task_add({"name": p["name"], "path": p["path"]}, "render me", "scout")
    # resources/list advertises the ui:// app with the MCP-App mime type
    lst = turing_mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "resources/list"})
    res = lst["result"]["resources"][0]
    assert res["uri"] == turing_core.APP_RESOURCE_URI
    assert res["mimeType"] == "text/html;profile=mcp-app"
    # resources/read returns HTML with the live data BAKED IN (works with no JS)
    rd = turing_mcp.handle({"jsonrpc": "2.0", "id": 2, "method": "resources/read",
                            "params": {"uri": turing_core.APP_RESOURCE_URI}})
    c = rd["result"]["contents"][0]
    assert c["mimeType"] == "text/html;profile=mcp-app"
    assert "fleet board" in c["text"]
    assert "render me" in c["text"]          # the task is baked into the static HTML
    assert p["name"] in c["text"]
    # unknown resource → JSON-RPC error, not a crash
    bad = turing_mcp.handle({"jsonrpc": "2.0", "id": 3, "method": "resources/read",
                             "params": {"uri": "ui://nope"}})
    assert bad["error"]["code"] == -32602


def test_turing_ui_tool_returns_model(turing_home, make_project):
    p = make_project(backlog=0, blocked=0)
    turing_core.register(p["path"])
    turing_core.task_add({"name": p["name"], "path": p["path"]}, "do Y", "scout")
    r = _call("turing_ui", rid=7)
    res = r["result"]
    assert res["_meta"]["ui"]["resourceUri"] == turing_core.APP_RESOURCE_URI
    assert res["structuredContent"]["totals"]["projects"] >= 1
    assert "board" in res["content"][0]["text"].lower()


def test_app_model_has_all_fleet_collections(turing_home, make_project):
    turing_core.register(make_project()["path"])
    m = turing_core.app_model()
    for k in ("projects", "tasks", "agents", "squads", "autopilots", "skills", "activity", "totals"):
        assert k in m, f"missing model key {k}"
    for k in ("projects", "open_tasks", "blocked", "done", "agents", "squads",
              "autopilots", "skills", "by_status"):
        assert k in m["totals"], f"missing total {k}"


def test_render_app_injects_model_into_spa(turing_home, make_project):
    turing_core.register(make_project()["path"])
    html = turing_core.render_app()
    assert "/*__MODEL__*/null" not in html      # the data placeholder was substituted
    assert "renderShell" in html                 # the SPA shell is present
    assert 'class="kanban"' in html or "viewBoard" in html


def test_frontmatter_parses_value_and_block_scalar():
    fm = turing_core._frontmatter("---\nname: foo\ntools: [Read, Write]\n"
                                  "description: >-\n  a long\n  summary\n---\nbody")
    assert fm["name"] == "foo"
    assert fm["description"] == "a long summary"
    assert "Read" in fm["tools"]


def test_turing_team_via_mcp(turing_home, make_project):
    """turing_team rolls up audit.jsonl per agent; ?agent= returns one teammate."""
    p = make_project(backlog=0, blocked=0)
    turing_core.register(p["path"])
    e = {"name": p["name"], "path": p["path"]}
    (Path(p["path"]) / ".claude" / "agents" / "scout.md").write_text(
        "---\nname: scout\n---\n# scout\n", encoding="utf-8")
    t = turing_core.task_add(e, "ship", assignee="scout")
    turing_core.task_move(e, t["id"], "Done")
    r = _call("turing_team", {"project": p["name"]})
    assert "scout" in r["result"]["content"][0]["text"] and "done=1" in r["result"]["content"][0]["text"]
    r = _call("turing_team", {"project": p["name"], "agent": "scout"})
    assert "done=1" in r["result"]["content"][0]["text"]
    assert "not found" in _call("turing_team", {"project": "ghost"})["result"]["content"][0]["text"].lower()


def test_turing_task_harvest_via_mcp(turing_home, make_project):
    """turing_task_harvest creates skills/<slug>/SKILL.md from a Done task; non-Done → error."""
    p = make_project(backlog=0, blocked=0)
    turing_core.register(p["path"])
    e = {"name": p["name"], "path": p["path"]}
    t = turing_core.task_add(e, "Build The Index", assignee="@you")
    turing_core.task_move(e, t["id"], "Done")
    r = _call("turing_task_harvest", {"project": p["name"], "task": t["id"]})
    assert "build-the-index" in r["result"]["content"][0]["text"]
    assert (Path(p["path"]) / "skills" / "build-the-index" / "SKILL.md").exists()
    # a non-Done task surfaces as an MCP tool error
    t2 = turing_core.task_add(e, "not yet", assignee="@you")
    r2 = _call("turing_task_harvest", {"project": p["name"], "task": t2["id"]})
    assert r2["result"].get("isError")
