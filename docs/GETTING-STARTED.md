# Getting started — using the Turing Agents app

A 5-minute guide for someone new. By the end you'll have the **dashboard open in
your browser**, showing your projects, agents, and task board — and you'll know
the three ways to use it.

> **What this is.** Turing Agents manages your Claude Code / Cowork projects as a
> team of agents you assign work to — a shared task board, agent teammates,
> squads, autopilots, and an activity log — all **file-native** (it reads plain
> files in your repos; no database, no cloud). The *app* is the UI + control
> plane over all of that.

---

## 1. Requirements

- **Python 3.9+** — that's it. The app is pure standard library (no `pip install`).
- macOS or Linux.
- *(Optional)* **Claude Code** (`claude` CLI) — only needed if you want the
  in-Cowork panel or automatic evolution. The browser app works without it.

Check Python:
```bash
python3 --version      # 3.9 or newer
```

## 2. Get it

```bash
git clone https://github.com/nithun/turing-agents.git
cd turing-agents
```

*(Optional)* put the `turing` command on your PATH so you can type `turing …`
instead of `python3 app/cli/turing …`:
```bash
ln -s "$(pwd)/app/cli/turing" /usr/local/bin/turing
```
This guide uses `turing` — if you skipped the symlink, just replace it with
`python3 app/cli/turing` everywhere.

## 3. Register a project

The app shows a **fleet** of projects from a local registry (`~/.turing-agents/`).
A folder counts as a project if it has a `CLAUDE.md` and a `.claude/agents/`
directory. To explore right now, register this repo itself:

```bash
turing register .
turing list
```
```
1 project(s):
  turing-agents          always-on   tasks:13  lessons:12  profiled   v0.3.0-dev
```

Later, register your own projects the same way:
```bash
turing register /path/to/your/project
```
> Don't have a Turing Agents project yet? Pull this repo into a new folder and run
> `scripts/init-project.sh` to scaffold the framework into it, then register it.

## 4. Open the dashboard — three ways

### A. As a browser app  ← recommended, works everywhere

```bash
turing serve --open       # → http://127.0.0.1:8765
```
A full dashboard opens in your browser and **updates live** (it watches your
files — move a task and the board refreshes itself). Stop it with `Ctrl-C`.
Pick a different port with `--port 9000`.

### B. Inside Claude Cowork / Code (a panel in the chat)

Register the extension once, then just ask Claude:
```bash
claude mcp add -s user turing-agents -- python3 "$(pwd)/app/mcp/turing_mcp.py"
```
In any Cowork/Code session say **"show me the turing board"** → the same
dashboard renders as a panel in the conversation. (See
[app/mcp/SETUP.md](../app/mcp/SETUP.md) for details.)

> If your client shows only a text summary instead of the panel, your Claude
> version doesn't render embedded UI from a local extension yet — just use the
> **browser app** (option A); it's the identical dashboard.

### C. A quick static overview

```bash
turing dashboard --open    # writes & opens ~/.turing-agents/dashboard.html
```
A simple, non-interactive snapshot — handy when you just want a glance.

## 5. Tour the dashboard

The browser app and the Cowork panel are the **same UI**. Left is a sidebar; the
main area shows the selected view.

```
┌──────────────┬─────────────────────────────────────────────┐
│ Turing Agents│  Board  13                  🔍 Search  ☼  ↻ │
│              ├─────────────────────────────────────────────┤
│  Inbox       │  Backlog   Assigned   In Progress   Review …│
│  My Tasks    │  ┌──────┐                                    │
│  WORKSPACE   │  │ T-013│  …kanban cards: id, project,       │
│  Board       │  │ title│   title, assignee avatar…          │
│  Projects    │  └──────┘                                    │
│  Autopilots  │                                              │
│  Agents      │                                              │
│  Squads      │                                              │
│  Usage       │                                              │
│  CONFIGURE   │                                              │
│  Runtimes    │                                              │
│  Skills      │                                              │
│  Settings    │                                              │
└──────────────┴─────────────────────────────────────────────┘
```

| View | What it shows |
|---|---|
| **Inbox** | Activity timeline — transitions, evolutions, interactions across your fleet |
| **My Tasks** | Tasks assigned to you (`@you`) |
| **Board** | Kanban of all tasks by lifecycle (Backlog → Assigned → In Progress → Blocked → Review → Done) |
| **Projects** | Each registered project: daemon state, open/blocked counts, version, latest change |
| **Autopilots** | Recurring routines (schedule + which agent), enabled/paused |
| **Agents** | Your teammates — name, role, task count, model. Click a row for details |
| **Squads** | Agent squads with their leader (crown) and members |
| **Usage** | KPI tiles + tasks-by-status chart + most-assigned-teammates leaderboard |
| **Runtimes** | Daemon health per project (+ the fleet conductor) |
| **Skills** | Reusable playbooks the team has accumulated |
| **Settings** | Theme (light/dark) and an at-a-glance about/daemons panel |

Also: **⌘K / Ctrl-K** opens a command palette (jump to any view, task, or agent);
the **☼** button toggles light/dark; **↻** refreshes; click a **task** or
**agent** to open a detail drawer.

## 6. Get work done — drive the board

You can move work three ways; they all edit the same files, so they stay in sync.

**In the browser UI:** open the **Board**, click a task card → the detail drawer
has **Move to** buttons that write the board immediately (and the page live-updates).

**From the terminal:**
```bash
turing task list   <project>                       # see the board
turing task add    <project> "Write the README"    # add to Backlog
turing task assign <project> T-005 scout           # assign to a teammate
turing task move   <project> T-005 "In Progress"   # move it
```

**In Cowork, just ask Claude** (with the extension from step 4B): *"add a task to
turing-agents to write the README"*, *"move T-005 to In Progress"*, *"what's
blocked across my projects?"*.

## 7. Command reference (`turing …`)

| Command | Does |
|---|---|
| `turing register <path>` | add a project to your fleet |
| `turing unregister <name>` | remove it from the fleet (doesn't touch the repo) |
| `turing list` | list projects + status |
| `turing status [name]` | detailed status (all, or one project) |
| `turing serve [--port N] [--open]` | run the dashboard as a live browser app |
| `turing dashboard [--open]` | write/open the static HTML overview |
| `turing task list\|add\|move\|assign <project> …` | drive a project's board |
| `turing conduct [--evolve]` | one fleet tick over all projects (see §9) |
| `turing evolve\|pause\|resume <name>` | run / pause / resume a project's self-improvement |

## 8. Cowork (MCP) tools

Once the extension is added (step 4B), these are available by just talking to Claude:

| Tool | Ask for it like |
|---|---|
| `turing_ui` | "show me the turing board" (opens the dashboard panel) |
| `turing_list` / `turing_status` | "list my projects" / "status of X" |
| `turing_task_*` | "add/move/assign a task …" |
| `turing_register` / `turing_unregister` | "register /path with turing" |
| `turing_conduct` | "manage my fleet" |
| `turing_evolve` / `turing_pause` / `turing_resume` | "evolve X" / "pause X's daemon" |

## 9. Fleet & automation (optional)

- **One tick over everything:** `turing conduct` refreshes every project's status
  and surfaces issues; add `--evolve` to also run self-improvement where there's
  new activity. In Cowork: *"manage my fleet."*
- **Autopilots** are recurring routines defined per project in `autopilots/<name>.md`
  (e.g. a daily standup, a weekly retrospective). They show up in the **Autopilots** view.
- **Always-on background** (advanced, opt-in): `scripts/install.sh --daemon` runs
  the curator headless on a schedule. See [ACTIVATING-THE-DAEMON.md](../ACTIVATING-THE-DAEMON.md).
  Pause anytime: `touch .claude/daemon/DISABLED`.

## 10. Troubleshooting

| Symptom | Fix |
|---|---|
| `Not a Turing Agents project` on register | The folder needs `CLAUDE.md` + `.claude/agents/`. Scaffold one with `scripts/init-project.sh`. |
| `turing: command not found` | You skipped the symlink — use `python3 app/cli/turing …`, or redo the `ln -s` in step 2. |
| Browser app won't start / port busy | Pick another port: `turing serve --port 9000`. It binds to `127.0.0.1` (local only). |
| Cowork shows only text, no panel | Your Claude client doesn't render embedded UI from a local extension yet — use the **browser app** (`turing serve`). |
| Board / agents look empty | Register a project first (`turing register .`) and make sure it has a `tasks/BOARD.md` and `.claude/agents/`. |
| `python3` is older than 3.9 | Install a newer Python; the app uses 3.9+ syntax. |

## Where to go next

- **[README.md](../README.md)** — what Turing Agents is and the big picture.
- **[WORKFLOW.md](../WORKFLOW.md)** — the task-type → path map for day-to-day work.
- **[app/README.md](../app/README.md)** — the control-plane architecture (core + surfaces).
- **[app/mcp/SETUP.md](../app/mcp/SETUP.md)** — full Cowork extension setup.
- **[CLAUDE.md](../CLAUDE.md)** — how the self-evolving framework actually works.
