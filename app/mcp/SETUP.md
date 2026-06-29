# Adding the Turing Agents extension to Claude Cowork / Code

This registers the MCP server so you can manage all your Turing Agents projects **from inside any Claude session** — Cowork becomes the dashboard. No Docker, no server to keep running; it starts on demand and speaks to Claude over stdio.

## Register (user scope, so it's available in every project)

```bash
# from the turing-agents repo:
ABS="$(pwd)/app/mcp/turing_mcp.py"
claude mcp add -s user turing-agents -- python3 "$ABS"

# verify
claude mcp list
```

That's it. Python 3.9+ is the only requirement (no pip installs — the server is pure standard library).

## Use it (just talk to Claude)

In any Cowork / Code session:

- *"show me the turing board"* / *"open the dashboard UI"* → `turing_ui` (renders the **interactive panel inside the chat**)
- *"list my turing agents projects"* → `turing_list`
- *"what's the status of project X"* → `turing_status`
- *"register /path/to/my/project with turing"* → `turing_register`
- *"evolve project X"* → `turing_evolve`
- *"pause / resume X's daemon"* → `turing_pause` / `turing_resume`
- *"write the static dashboard file"* → `turing_dashboard`

## Seeing the UI (the in-chat dashboard)

`turing_ui` is an **MCP App**: the server hands the host one self-contained HTML
SPA (`ui://turing/dashboard.html`, `text/html;profile=mcp-app`) that renders a
full **management dashboard** right in the conversation — a collapsible
sidebar (Inbox · My Tasks · Board · Projects · Autopilots · Agents · Squads ·
Usage · Runtimes · Skills · Settings), a kanban **Board** with status pie-glyphs,
an **Agents** table, **Squads** with leader/members, **Usage** KPIs + charts, an
**Activity** timeline, a **⌘K** command palette, light/dark themes, and click-in
task/agent detail drawers. Click **↻ Refresh** to re-read the files; it repaints
on board changes (via `ui/notifications/tool-result`).

- One asset (`app/core/dashboard.html`) renders from a single data projection
  (`turing_core.app_model()`), so the **same UI** also powers a future
  `turing serve` in a plain browser — no rewrite.
- **Requires a host that renders MCP-App UI.** If your client shows only the text
  summary (older client, or MCP-App UI not enabled for local stdio servers), open
  the **same dashboard in a browser** — it works regardless of MCP-App support:

  ```bash
  python3 app/cli/turing serve --open      # → http://127.0.0.1:8765  (live SSE)
  ```

  `turing serve` reuses the exact same `dashboard.html` asset (the page auto-
  detects the browser and switches to fetch/SSE/POST), so board actions and live
  updates work there too. `turing_dashboard` remains for a simple static overview.

## Tools exposed

| Tool | Does |
|---|---|
| `turing_ui` | render the **full management dashboard** in the chat (MCP App — board, agents, squads, autopilots, usage, activity, …) |
| `turing_list` | all projects + status |
| `turing_status` | one project's detail + latest evolution |
| `turing_register` / `turing_unregister` | add / remove a project |
| `turing_evolve` | trigger a project's `scripts/evolve.sh` |
| `turing_pause` / `turing_resume` | toggle a project's curator daemon |
| `turing_task_*` | list / add / move / assign tasks on a project's board |
| `turing_dashboard` | write the static HTML overview to a file |

## Remove

```bash
claude mcp remove turing-agents
```

## Notes

- The server only **reads** project files and triggers each project's **own** scripts — projects stay fully isolated; nothing is shared between them.
- The registry lives at `~/.turing-agents/registry.json` (override with `TURING_HOME`).
- Same engine as the `turing` CLI — see `app/README.md`.
