"""End-to-end journey over the LIVE `turing serve` HTTP API.

This is the closest analogue to a Playwright e2e for our stack: there is no
browser engine, so we drive the *real* HTTP control plane black-box. We spin up
`serve.make_server(0)` on an ephemeral port in a background thread (the `_running`
helper from test_serve), register a throwaway `make_project()`, then walk one user
through a FULL lifecycle — add → comment+mention → assign → move → harvest → inbox →
team — reading GET /api/model between steps and asserting state at every transition.

Everything that would shell out to claude or gh is out of this path (the journey only
hits pure file-native verbs), so the test is deterministic and never spawns a subprocess.
"""
import json
from pathlib import Path

import serve
import turing_core
from test_serve import _get, _post, _running  # reuse the HTTP helpers, single source


def _model_task(base, project, tid):
    """Read GET /api/model and return the one task dict (the projection the UI renders)."""
    _, body = _get(base + "/api/model")
    tasks = [t for t in json.loads(body)["tasks"] if t["id"] == tid]
    assert tasks, f"task {tid} missing from /api/model"
    return tasks[0]


def test_e2e_full_task_journey(turing_home, make_project):
    """One project, one task, the whole life — priorities/labels + comments + inbox +
    lifecycle + harvest + team, all black-box over HTTP."""
    p = make_project(backlog=0, blocked=0)
    turing_core.register(p["path"])
    proj = p["name"]
    httpd = serve.make_server(0)            # ephemeral port
    base = _running(httpd)
    try:
        # 1) ADD a task with priority + labels → it lands in Backlog with both.
        st, r = _post(base + "/api/task/add",
                      {"project": proj, "title": "ship the e2e",
                       "priority": "High", "labels": ["e2e"]})
        assert st == 200 and r["ok"]
        tid = r["result"]["id"]
        assert r["result"]["priority"] == "High" and r["result"]["labels"] == ["e2e"]
        t = _model_task(base, proj, tid)
        assert t["status"] == "Backlog" and t["priority"] == "High" and t["labels"] == ["e2e"]

        # 2) COMMENT mentioning @you → the thread shows it AND the inbox gets an unread mention.
        st, r = _post(base + "/api/task/comment",
                      {"project": proj, "task": tid, "body": "@you please review", "author": "@scout"})
        assert st == 200 and r["ok"]
        t = _model_task(base, proj, tid)
        assert any(c["body"] == "@you please review" for c in t["comments"])
        st, body = _get(base + "/api/inbox?project=" + proj + "&unread=1")
        items = json.loads(body)["items"]
        assert any(n["type"] == "mention" and not n["read"] and n["ref"] == tid for n in items)

        # 3) ASSIGN to @you → task moves to Assigned + an "assigned" inbox notification appears.
        st, r = _post(base + "/api/task/assign", {"project": proj, "task": tid, "assignee": "@you"})
        assert st == 200 and r["ok"] and r["result"]["status"] == "Assigned"
        assert _model_task(base, proj, tid)["status"] == "Assigned"
        st, body = _get(base + "/api/inbox?project=" + proj + "&unread=1")
        items = json.loads(body)["items"]
        assert any(n["type"] == "assigned" and not n["read"] and n["ref"] == tid for n in items)

        # 4) MOVE through the lifecycle: In Progress → Review → Done, asserting each transition.
        for status in ("In Progress", "Review", "Done"):
            st, r = _post(base + "/api/task/move", {"project": proj, "task": tid, "status": status})
            assert st == 200 and r["ok"] and r["result"]["to"] == status
            assert _model_task(base, proj, tid)["status"] == status

        # 5) HARVEST the now-Done task → skills/<slug>/SKILL.md is created under the temp project.
        st, r = _post(base + "/api/task/harvest", {"project": proj, "task": tid})
        assert st == 200 and r["ok"]
        slug = r["result"]["skill"]
        skill_md = Path(p["path"]) / "skills" / slug / "SKILL.md"
        assert skill_md.exists()
        assert "ship the e2e" in skill_md.read_text(encoding="utf-8")

        # 6) MARK ALL READ → the unread inbox is now empty.
        st, r = _post(base + "/api/inbox/read", {"project": proj})
        assert st == 200 and r["ok"] and r["result"]["unread"] == 0
        st, body = _get(base + "/api/inbox?project=" + proj + "&unread=1")
        assert json.loads(body)["items"] == []

        # 7) TEAM rollup reflects the Done task for the assignee (@you).
        st, body = _get(base + "/api/team?project=" + proj)
        roster = json.loads(body)["team"]
        done_total = sum(a.get("tasks_done", 0) for a in roster.values())
        assert done_total >= 1
        assert roster.get("@you", {}).get("tasks_done", 0) >= 1
    finally:
        httpd.shutdown(); httpd.server_close()
