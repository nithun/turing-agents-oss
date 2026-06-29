#!/usr/bin/env python3
"""Turing Agents — MCP server surface (the Claude Cowork / Code extension).

A zero-dependency MCP stdio server (JSON-RPC 2.0, newline-delimited) over the SAME
core engine the CLI uses. Add it to Claude Cowork/Code and you manage all your
Turing Agents projects by talking to Claude — list them, check status, trigger an
evolve, pause/resume — without leaving your session. No DB, no web server, no Docker.

Register it (see app/mcp/SETUP.md):
  claude mcp add turing-agents -- python3 /abs/path/to/app/mcp/turing_mcp.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "core"))
import turing_core as core  # noqa: E402

SERVER = {"name": "turing-agents", "version": "0.3.0"}
DEFAULT_PROTOCOL = "2024-11-05"

TOOLS = [
    {"name": "turing_list", "description": "List all registered Turing Agents projects with their status (daemon, open tasks, lessons, version).",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "turing_status", "description": "Detailed status of one project (or all if name omitted), including its latest evolution digest.",
     "inputSchema": {"type": "object", "properties": {"name": {"type": "string", "description": "project name (optional)"}}}},
    {"name": "turing_register", "description": "Register a Turing Agents project by absolute path so it shows up in the control plane.",
     "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
    {"name": "turing_unregister", "description": "Remove a project from the registry (does not touch the repo).",
     "inputSchema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
    {"name": "turing_evolve", "description": "Trigger a project's own evolution run (scripts/evolve.sh).",
     "inputSchema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
    {"name": "turing_pause", "description": "Pause a project's curator daemon.",
     "inputSchema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
    {"name": "turing_resume", "description": "Resume a project's curator daemon.",
     "inputSchema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
    {"name": "turing_dashboard", "description": "Generate the static HTML dashboard and return its file path.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "turing_dispatch", "description": "Spawn a project's dispatcher HEADLESS to work the board: route every unassigned Backlog task to the right specialist per .claude/squads.md and update the board. Fire-and-forget; needs the claude CLI on PATH.",
     "inputSchema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
    {"name": "turing_github_sync", "description": "Link a project's GitHub PRs to board tasks via the `gh` CLI (uses your existing gh auth — needs gh installed + authed in the repo). A PR referencing a T-NNN task id (in its title/branch/body) is linked into tasks/pr-links.jsonl; a MERGED PR auto-moves its task to Done. Returns how many links and which tasks closed.",
     "inputSchema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
    {"name": "turing_conduct", "description": "Run one autonomous fleet tick across ALL projects: refresh status, surface issues, regenerate the dashboard, and (if evolve=true) trigger evolves where there's new session activity.",
     "inputSchema": {"type": "object", "properties": {"evolve": {"type": "boolean", "description": "also trigger evolves (default false)"}, "dispatch": {"type": "boolean", "description": "also spawn each project's headless dispatcher for unassigned Backlog tasks (default false)"}, "autopilots": {"type": "boolean", "description": "also fire each project's due autopilots on their cadence (default false)"}}}},
    {"name": "turing_autopilot_run", "description": "Fire one of a project's autopilots (a recurring routine defined in autopilots/<name>.md) now — the manual \"Run now\". create_issue mode queues a board task for the autopilot's agent; run_only mode spawns the agent HEADLESS (gated by the claude CLI + the kill-switch). Records the run to .claude/memory/autopilot-runs.jsonl.",
     "inputSchema": {"type": "object", "properties": {"project": {"type": "string"}, "name": {"type": "string", "description": "autopilot name (the autopilots/<name>.md stem or its header name)"}}, "required": ["project", "name"]}},
    {"name": "turing_task_list", "description": "List a project's tasks with their lifecycle status (Backlog/Assigned/In Progress/Blocked/Review/Done/Dropped).",
     "inputSchema": {"type": "object", "properties": {"project": {"type": "string"}}, "required": ["project"]}},
    {"name": "turing_task_add", "description": "Add a task to a project's board. Unassigned → Backlog; with an assignee → Assigned. Optional priority (Urgent|High|Medium|Low), labels, and a due date (YYYY-MM-DD). Logs a transition event.",
     "inputSchema": {"type": "object", "properties": {"project": {"type": "string"}, "title": {"type": "string"}, "assignee": {"type": "string"}, "priority": {"type": "string", "description": "Urgent|High|Medium|Low (default Medium)"}, "labels": {"type": "array", "items": {"type": "string"}}, "due": {"type": "string", "description": "due date YYYY-MM-DD (optional)"}}, "required": ["project", "title"]}},
    {"name": "turing_task_move", "description": "Move a task to a new lifecycle status (the transition). Logs an S_t→A→S_{t+1} event to the project's audit.jsonl.",
     "inputSchema": {"type": "object", "properties": {"project": {"type": "string"}, "task": {"type": "string", "description": "task id e.g. T-003"}, "status": {"type": "string", "description": "Backlog|Assigned|In Progress|Blocked|Review|Done|Dropped"}}, "required": ["project", "task", "status"]}},
    {"name": "turing_task_assign", "description": "Assign a task to a teammate (agent name) or @you; moves Backlog→Assigned. Logs a transition.",
     "inputSchema": {"type": "object", "properties": {"project": {"type": "string"}, "task": {"type": "string"}, "assignee": {"type": "string"}}, "required": ["project", "task", "assignee"]}},
    {"name": "turing_task_set", "description": "Set a task's priority (Urgent|High|Medium|Low), labels, and/or due date (YYYY-MM-DD; pass \"\" to clear).",
     "inputSchema": {"type": "object", "properties": {"project": {"type": "string"}, "task": {"type": "string"}, "priority": {"type": "string"}, "labels": {"type": "array", "items": {"type": "string"}}, "due": {"type": "string", "description": "due date YYYY-MM-DD, or \"\" to clear"}}, "required": ["project", "task"]}},
    {"name": "turing_task_comment", "description": "Post a comment to a task's activity thread (the collaboration primitive — an @mention in the body is how you hand work to a teammate). Appends to tasks/comments.jsonl and logs the event.",
     "inputSchema": {"type": "object", "properties": {"project": {"type": "string"}, "task": {"type": "string", "description": "task id e.g. T-003"}, "body": {"type": "string"}, "author": {"type": "string", "description": "comment author (agent name or @you; default @you)"}}, "required": ["project", "task", "body"]}},
    {"name": "turing_task_harvest", "description": "Harvest a DONE task into a starter skill: writes skills/<slug>/SKILL.md under the project (slug = kebab-case of the task title), seeded from the task title + its comments as a stub for the user/skill-smith to refine. Refuses a non-Done task or an existing skill. The team gets stronger over time (skill compounding).",
     "inputSchema": {"type": "object", "properties": {"project": {"type": "string"}, "task": {"type": "string", "description": "task id e.g. T-003 (must be Done)"}}, "required": ["project", "task"]}},
    {"name": "turing_team", "description": "Per-teammate profiles rolled up from .claude/memory/audit.jsonl: for each agent, tasks_done / open / last_active. Pass a single agent name to get just that teammate. Read-only.",
     "inputSchema": {"type": "object", "properties": {"project": {"type": "string"}, "agent": {"type": "string", "description": "one teammate (optional — omit for the whole team)"}}, "required": ["project"]}},
    {"name": "turing_chat", "description": "Send a message in a PRIVATE 1:1 chat with one agent (a teammate). Sandboxed — the agent does not see or touch the board; this is just a direct conversation, persisted to .claude/memory/chats/<agent>.jsonl. Use to ask an agent something directly rather than assigning board work.",
     "inputSchema": {"type": "object", "properties": {"project": {"type": "string"}, "agent": {"type": "string", "description": "agent (teammate) name"}, "body": {"type": "string"}}, "required": ["project", "agent", "body"]}},
    {"name": "turing_chat_reply", "description": "Spawn the agent HEADLESS so it actually replies in your private 1:1 chat (the assistant turn). Reads the sandboxed thread, writes the agent's reply back to .claude/memory/chats/<agent>.jsonl — never the board. Fire-and-forget; needs the claude CLI on PATH and is gated by the kill-switch (returns replied=false, reason=paused when the project or fleet is paused). Call after turing_chat to get the agent's response.",
     "inputSchema": {"type": "object", "properties": {"project": {"type": "string"}, "agent": {"type": "string", "description": "agent (teammate) name"}}, "required": ["project", "agent"]}},
    {"name": "turing_inbox", "description": "List a project's UNREAD notifications targeting you (assignments, @mentions, failures) — the inbox hub, newest first. Each item has a severity (action_required|attention|info), title, type, and ref (the task id, if any).",
     "inputSchema": {"type": "object", "properties": {"project": {"type": "string"}}, "required": ["project"]}},
    {"name": "turing_ui", "description": "Open the interactive Turing Agents fleet board as a UI panel inside the chat — projects, daemon state, and the task board, rendered live (MCP App). Use when the user wants to SEE the dashboard, not just read a list.",
     "inputSchema": {"type": "object", "properties": {}},
     "_meta": {"ui": {"resourceUri": core.APP_RESOURCE_URI}}},
]


def _line(s: dict) -> str:
    return json.dumps(s)


def _status_line(s: dict) -> str:
    if not s.get("exists"):
        return f"- {s['name']}: MISSING ({s['path']})"
    return (f"- {s['name']}: daemon={s['daemon']}, open_tasks={s['open_tasks']}, "
            f"lessons={s['lessons']}, {'profiled' if s['profiled'] else 'unprofiled'}, v{s['version']}")


def call_tool(name: str, args: dict) -> str:
    if name == "turing_list":
        st = core.all_status()
        return "No projects registered." if not st else "\n".join(_status_line(s) for s in st)

    if name == "turing_status":
        entries = core.load_registry()
        if args.get("name"):
            e = core.find(args["name"])
            if not e:
                return f"Not found: {args['name']}"
            entries = [e]
        out = []
        for e in entries:
            s = core.project_status(e)
            out.append(_status_line(s))
            if s.get("exists") and s.get("last_evolution"):
                out.append("  latest: " + s["last_evolution"].splitlines()[0])
        return "\n".join(out) or "No projects registered."

    if name == "turing_register":
        r = core.register(args["path"])
        return f"{'Already registered' if r['already'] else 'Registered'}: {r['name']} ({r['path']})"

    if name == "turing_unregister":
        return "Unregistered." if core.unregister(args["name"]) else f"Not found: {args['name']}"

    if name in ("turing_evolve", "turing_pause", "turing_resume"):
        e = core.find(args["name"])
        if not e:
            return f"Not found: {args['name']}"
        if name == "turing_evolve":
            core.evolve(e); return f"Evolve triggered for {e['name']}."
        if name == "turing_pause":
            core.pause(e); return f"Paused {e['name']}."
        core.resume(e); return f"Resumed {e['name']}."

    if name == "turing_dashboard":
        return f"Dashboard written to {core.write_dashboard()}"

    if name == "turing_dispatch":
        e = core.find(args["name"])
        if not e:
            return f"Not found: {args['name']}"
        r = core.dispatch_project(e)
        if not r.get("dispatched"):
            return f"Not dispatched for {r['project']}: {r.get('reason', 'unknown')}."
        return f"Dispatch triggered for {r['project']} — the headless dispatcher is working the board."

    if name == "turing_github_sync":
        e = core.find(args["name"])
        if not e:
            return f"Not found: {args['name']}"
        r = core.github_sync(e)
        moved = r["moved_to_done"]
        return (f"GitHub sync: linked {r['linked']} PR<->task link(s), "
                f"moved {len(moved)} to Done"
                + (f" ({', '.join(moved)})" if moved else "") + ".")

    if name == "turing_chat":
        e = core.find(args.get("project", ""))
        if not e:
            return f"Project not found: {args.get('project')}"
        r = core.chat_send(e, args["agent"], args["body"])
        return f"Sent to {r['agent']} in your private chat."

    if name == "turing_chat_reply":
        e = core.find(args.get("project", ""))
        if not e:
            return f"Project not found: {args.get('project')}"
        r = core.chat_reply(e, args["agent"])
        if not r.get("replied"):
            return f"No reply spawned for {args['agent']}: {r.get('reason', 'unknown')}."
        return f"{r['agent']} is replying headless in your private chat — refresh to see it."

    if name.startswith("turing_task_"):
        e = core.find(args.get("project", ""))
        if not e:
            return f"Project not found: {args.get('project')}"
        if name == "turing_task_list":
            tasks = core.task_list(e)
            if not tasks:
                return "No tasks."
            return "\n".join(f"- {t['id']} [{t['status']}] {t['title']} "
                             f"({t['assignee']}, {t.get('priority', 'Medium')})" for t in tasks)
        if name == "turing_task_add":
            r = core.task_add(e, args["title"], args.get("assignee", "@you"),
                              args.get("priority", "Medium"), args.get("labels"),
                              args.get("due", ""))
            due = f", due {r['due']}" if r.get("due") else ""
            return f"Added {r['id']} → {r['status']} ({r['assignee']}, {r['priority']}{due})."
        if name == "turing_task_set":
            r = core.task_set(e, args["task"], args.get("priority"), args.get("labels"),
                              args.get("due"))
            return f"{r['id']}: priority={r['priority']} labels={r['labels']} due={r['due'] or '—'}."
        if name == "turing_task_comment":
            r = core.task_comment(e, args["task"], args.get("body", ""), args.get("author", "@you"))
            return f"Commented on {r['task']} as {r['author']}."
        if name == "turing_task_harvest":
            r = core.harvest_skill(e, args["task"])
            return f"Harvested {args['task']} → skills/{r['skill']}/SKILL.md."
        if name == "turing_task_move":
            r = core.task_move(e, args["task"], args["status"])
            return f"{r['id']}: {r['from']} → {r['to']}."
        if name == "turing_task_assign":
            r = core.task_assign(e, args["task"], args["assignee"])
            return f"{r['id']} assigned to {r['assignee']} ({r['status']})."

    if name == "turing_team":
        e = core.find(args.get("project", ""))
        if not e:
            return f"Project not found: {args.get('project')}"
        if args.get("agent"):
            r = core.agent_profile(e, args["agent"])
            return (f"- {args['agent']}: done={r['tasks_done']}, open={r['open']}, "
                    f"last_active={r['last_active'] or '—'}")
        roster = core.team(e)
        if not roster:
            return "No teammate activity yet."
        return "\n".join(f"- {ag}: done={s['tasks_done']}, open={s['open']}, "
                         f"last_active={s['last_active'] or '—'}"
                         for ag, s in sorted(roster.items()))

    if name == "turing_inbox":
        e = core.find(args.get("project", ""))
        if not e:
            return f"Project not found: {args.get('project')}"
        items = core.inbox(e, unread_only=True)
        if not items:
            return "Inbox empty — no unread notifications."
        return "\n".join(f"- [{it['severity']}] {it['title']}"
                         + (f" ({it['ref']})" if it.get("ref") else "") for it in items)

    if name == "turing_autopilot_run":
        e = core.find(args.get("project", ""))
        if not e:
            return f"Project not found: {args.get('project')}"
        r = core.autopilot_run(e, args["name"], source="manual")
        return f"Autopilot {r['autopilot']}: {r['status']} ({r['mode']}) — {r['detail']}."

    if name == "turing_conduct":
        r = core.conduct(trigger_evolve=bool(args.get("evolve")), dispatch=bool(args.get("dispatch")),
                         autopilots=bool(args.get("autopilots")))
        if r.get("disabled"):
            return "Conductor is paused (~/.turing-agents/DISABLED)."
        out = [f"Fleet tick {r['ts']} — {len(r['projects'])} project(s):"]
        for p in r["projects"]:
            extra = (" — " + "; ".join(p["issues"])) if p["issues"] else ""
            out.append(f"- {p['name']}: {p['action']}{extra}")
        return "\n".join(out)

    raise ValueError(f"unknown tool: {name}")


def handle(req: dict):
    """Return a JSON-RPC response dict, or None for notifications."""
    method = req.get("method")
    rid = req.get("id")

    if method == "initialize":
        proto = (req.get("params") or {}).get("protocolVersion", DEFAULT_PROTOCOL)
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": proto,
            "capabilities": {"tools": {}, "resources": {}},  # resources → serves the UI panel
            "serverInfo": SERVER,
        }}

    if method in ("notifications/initialized", "initialized"):
        return None  # notification

    if method == "ping":
        return {"jsonrpc": "2.0", "id": rid, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}

    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"resources": [{
            "uri": core.APP_RESOURCE_URI, "name": "Turing fleet board",
            "description": "Interactive dashboard of all projects and their task boards.",
            "mimeType": core.APP_MIME,
        }]}}

    if method == "resources/read":
        uri = (req.get("params") or {}).get("uri", "")
        if uri != core.APP_RESOURCE_URI:
            return {"jsonrpc": "2.0", "id": rid,
                    "error": {"code": -32602, "message": f"unknown resource: {uri}"}}
        return {"jsonrpc": "2.0", "id": rid, "result": {"contents": [{
            "uri": core.APP_RESOURCE_URI, "mimeType": core.APP_MIME, "text": core.render_app(),
        }]}}

    if method == "tools/call":
        params = req.get("params") or {}
        name = params.get("name", "")
        if name == "turing_ui":  # the MCP App: result carries the model the UI repaints from
            model = core.app_model()
            t = model["totals"]
            summary = (f"Opened the Turing fleet board — {t['projects']} project(s), "
                       f"{t['open_tasks']} open task(s), {t['blocked']} blocked.")
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": summary}],
                "structuredContent": model,
                "_meta": {"ui": {"resourceUri": core.APP_RESOURCE_URI}},
            }}
        try:
            text = call_tool(name, params.get("arguments") or {})
            return {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": text}]}}
        except Exception as e:  # surface tool errors as MCP tool errors
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": f"error: {e}"}], "isError": True}}

    if rid is not None:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"method not found: {method}"}}
    return None


def main() -> int:
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except ValueError:
            continue
        resp = handle(req)
        if resp is not None:
            sys.stdout.write(_line(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
