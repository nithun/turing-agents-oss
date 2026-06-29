"""Task lifecycle (B-015) — transitions over BOARD.md + transition-event logging."""
import json
from pathlib import Path

import turing_core


def _entry(p):
    return {"name": p["name"], "path": p["path"]}


def _audit(p):
    f = Path(p["path"]) / ".claude" / "memory" / "audit.jsonl"
    return [json.loads(x) for x in f.read_text().splitlines() if x.strip()] if f.exists() else []


def test_add_backlog_vs_assigned(make_project):
    p = make_project(backlog=0, blocked=0)
    e = _entry(p)
    r1 = turing_core.task_add(e, "unassigned thing")
    r2 = turing_core.task_add(e, "owned thing", "dispatcher")
    assert r1["status"] == "Backlog"
    assert r2["status"] == "Assigned" and r2["assignee"] == "dispatcher"
    by_id = {t["id"]: t for t in turing_core.task_list(e)}
    assert by_id[r1["id"]]["status"] == "Backlog"
    assert by_id[r2["id"]]["status"] == "Assigned"


def test_move_changes_status_and_logs_transition(make_project):
    p = make_project(backlog=0, blocked=0)
    e = _entry(p)
    tid = turing_core.task_add(e, "ship it", "feature-builder")["id"]
    r = turing_core.task_move(e, tid, "In Progress")
    assert r["from"] == "Assigned" and r["to"] == "In Progress"
    assert turing_core._find_task(turing_core.task_list(e), tid)["status"] == "In Progress"
    moves = [x for x in _audit(p) if x.get("task") == tid and x["action"] == "transition"]
    assert any(x["from"] == "Assigned" and x["to"] == "In Progress" for x in moves)


def test_assign_moves_backlog_to_assigned(make_project):
    p = make_project(backlog=0, blocked=0)
    e = _entry(p)
    tid = turing_core.task_add(e, "triage")["id"]
    r = turing_core.task_assign(e, tid, "scout")
    assert r["assignee"] == "scout" and r["status"] == "Assigned"


def test_invalid_status_raises(make_project):
    e = _entry(make_project())
    tid = turing_core.task_add(e, "x")["id"]
    try:
        turing_core.task_move(e, tid, "Nonsense")
        assert False, "should reject invalid status"
    except ValueError:
        pass


def test_unknown_task_raises(make_project):
    e = _entry(make_project())
    try:
        turing_core.task_move(e, "T-999", "Done")
        assert False, "should reject unknown task"
    except ValueError:
        pass


def test_roundtrip_preserves_existing_tasks(make_project):
    p = make_project(backlog=2, blocked=1)
    e = _entry(p)
    before = {t["id"] for t in turing_core.task_list(e)}
    assert len(before) >= 3  # 2 backlog + 1 blocked (+ a Done seed)
    turing_core.task_add(e, "fresh")
    after = {t["id"] for t in turing_core.task_list(e)}
    assert before.issubset(after) and len(after) == len(before) + 1


def test_full_lifecycle_logs_every_transition(make_project):
    p = make_project(backlog=0, blocked=0)
    e = _entry(p)
    tid = turing_core.task_add(e, "feature", "feature-builder")["id"]
    for st in ["In Progress", "Review", "Done"]:
        turing_core.task_move(e, tid, st)
    assert turing_core._find_task(turing_core.task_list(e), tid)["status"] == "Done"
    trans = [x for x in _audit(p) if x.get("task") == tid]
    # create (∅→Assigned) + 3 moves = 4 transition events — the MDLP substrate
    assert len(trans) >= 4
