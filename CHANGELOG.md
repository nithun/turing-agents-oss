# Changelog

All notable changes to Turing Agents. Versioned with git tags; pull a tag to start a new project from that release.

## Versioning policy (C2)

- **`v0.1.0`, `v0.2.0` are framework-only tags** — the per-project self-evolving template (`app/` control plane excluded). They were a transitional split while the framework matured.
- **From `v0.3.0`, a tag is the full product** — file-native framework **+** the `app/` control plane (the layered identity, L-010). The file-native core is canonical/required; the optional MDLP store layer is never bundled into a tag unless explicitly enabled.
- **`main`** is the development line; its `VERSION` carries a `-dev` suffix (currently `0.4.0-dev`).

## [Unreleased]

_In development on `main` (`0.4.0-dev`)._

## v0.3.0 — 2026-06-22 (full product: framework + control plane + dashboard UI)

A local-first way to manage multiple Turing Agents projects, as an extension of Claude Cowork — now with a full **management dashboard UI** you can open in Cowork (`turing_ui` MCP App) or in a browser (`turing serve`). No Docker, no Postgres, no web server — just Python 3.9+. New here? See [docs/GETTING-STARTED.md](docs/GETTING-STARTED.md).

> The optional MDLP analytics/learning layer is **not** part of this tag (evidence-gated, opt-in — see the versioning policy above).

### Added — `app/` control plane
- **Core engine** (`app/core/turing_core.py`) — project registry (`~/.turing-agents/`), reads each project's file-native state, triggers their own scripts. Fully isolated; read-only on project files.
- **CLI** (`app/cli/turing`) — `register · list · status · evolve · pause · resume · dashboard`. Verified working.
- **MCP server** (`app/mcp/turing_mcp.py`) — zero-dependency stdio MCP extension for Claude Cowork/Code (8 tools). Manage projects by talking to Claude. Verified (initialize/tools/list/tools/call).
- **`turing serve` — the dashboard as a real browser app** — a pure-stdlib local HTTP server (`app/core/serve.py`, bound to `127.0.0.1`) that serves the SAME `dashboard.html` asset the MCP App uses, so the full dashboard UI works in a plain browser regardless of MCP-App host support. `GET /` (the SPA), `GET /api/model` (the fleet JSON), `GET /api/events` (Server-Sent Events — pushes a fresh model when watched files change), `POST /api/task/{move,assign,add}` (drive the board from the browser). The page auto-detects http(s) and switches to fetch/SSE/POST; the same asset stays bridge-driven inside Cowork. CLI: `turing serve [--port] [--open]`. Verified end-to-end in a browser (render parity, live SSE push on file change, board-move round-trip); +2 tests.
- **Static HTML dashboard** — `turing dashboard` writes a zero-infra visual overview.
- **Interactive UI panel (MCP App)** — `turing_ui` renders a dashboard *inside* Cowork/Code as a live HTML panel (`ui://turing/dashboard.html`, `text/html;profile=mcp-app`), with a ↻ Refresh and repaint-on-change. Pure stdlib, no build step; a tiny postMessage bridge. Server contract verified end-to-end; in-client render depends on a host that supports MCP-App UI. The "see the UI, not the CLI" surface.
- **Management dashboard (UI)** — a self-contained SPA (`app/core/dashboard.html`) covering sidebar IA, kanban, status pie-glyphs, agent/squad/runtime visual systems, usage charts, activity timeline, command palette, and oklch design tokens, all rendered file-natively. Views: **Board** (kanban with the status-glyph system), **My Tasks**, **Projects**, **Agents** (table + detail drawer), **Squads** (leader/members, amber Crown chip), **Autopilots**, **Usage** (KPI tiles + Tasks-by-status bars + teammate leaderboard), **Runtimes** (daemon health), **Skills**, **Activity/Inbox** (timeline), **Settings** — plus a collapsible sidebar, ⌘K command palette, task/agent detail drawers, and light/dark themes. All views render from one projection (`app_model()` now reads agents/squads/autopilots/skills/activity from the canonical files), so the same asset will also power `turing serve` in a browser. Verified across all 11 views + both themes in a real browser; +4 tests.
- Architected as **core + thin surfaces** so a future desktop app is just one more surface over the same engine (no rewrite).

### Added — conductor (autonomous fleet manager)
- `conductor` (`app/agents/conductor.md`) — one overseer across ALL registered projects: refresh status, surface issues, refresh dashboard, trigger evolves where there's new activity. CLI `turing conduct [--evolve]`, MCP tool `turing_conduct`, daemon `app/scripts/conduct.sh` + `install-conductor.sh`. Writes `~/.turing-agents/FLEET-LOG.md`. Honors fleet + per-project kill-switches; isolation preserved.

### Added — testing
- **pytest** suite (`tests/`) with Frappe-style factory fixtures: 30 tests covering core (registry, status, board parsing, conductor), MCP protocol + tools, the CLI end-to-end, and bash guards. 89% core coverage.
- GitHub Actions CI (`.github/workflows/test.yml`) across Python 3.10–3.12; `scripts/test.sh` runner; `requirements-dev.txt`. Decision: use pytest, don't build a framework (even Frappe's is unittest + helpers).

### Notes
- The heavyweight Go+Postgres+Next.js platform is parked on the `platform-alpha` branch (revisit only for multi-user/multi-machine). The local `app/` is the chosen initial version.

## [0.1.0] — 2026-06-22

First public release. A self-evolving, team-organized agent framework for Claude Cowork + Claude Code.

### Self-evolving layer
- Read-first / reflect-after / evolve loop driven by `CLAUDE.md`.
- Memory: `project-profile`, append-and-supersede `lessons`, `patterns`, `glossary`, `circuit-breaker`, `interactions.jsonl`, `evolution-log.jsonl`.
- Meta-agents: `scout` (profile), `skill-smith`, `agent-smith`, `retrospective` (evolution engine with self-audit), `plugin-researcher` (online + MCP-registry tool discovery), `course-corrector` (drift diagnosis).
- Autonomous `curator` that watches all session transcripts and evolves the framework; optional always-on background daemon (launchd) — opt-in.
- Safety: every self-edit is a revertible git commit; circuit-breaker lanes; protected INVARIANTS fences.

### Teammates layer (agents as teammates — a file-native managed-agents model)
- Task board with lifecycle (`tasks/BOARD.md`) — assign work to agents like colleagues.
- `dispatcher` (squad leader) routes tasks to specialists per `.claude/squads.md`.
- Autopilots (`autopilots/`) — recurring routines run by the daemon (`scripts/autopilot.sh`).
- Per-agent audit log (`.claude/memory/audit.jsonl`, `scripts/audit.sh`).
- Skill compounding — completed reusable solutions harvested into portable `SKILL.md` skills.

### Tooling
- `scripts/`: `capture`, `orient`, `evolve`, `autopilot`, `audit`, `task`, `install`, `init-project`.
- Portable: `install.sh` generates the daemon for any path; `init-project.sh` resets state for a fresh project.
- MIT licensed.
