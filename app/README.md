# Turing Agents — local control plane (`app/`)

Manage all your Turing Agents projects from your local machine, as an **extension of Claude Cowork** — no Docker, no Postgres, no web server. It reads each project's file-native state directly and triggers each project's own scripts. Projects stay **fully isolated**.

## Architecture: core + surfaces (the base for a future desktop app)

```
                         ┌──────────────────────────────┐
   Claude Cowork/Code ──▶│  mcp/turing_mcp.py  (MCP)    │┐
   terminal ───────────▶ │  cli/turing         (CLI)   ││  thin surfaces
   future desktop app ──▶ │  (desktop/ — later)         │┘
                         └───────────────┬──────────────┘
                                         ▼
                         ┌──────────────────────────────┐
                         │  core/turing_core.py         │  the reusable ENGINE
                         │  registry · read state · act │
                         └───────────────┬──────────────┘
                                         ▼
                    your project repos (file-native, isolated)
                    + registry at ~/.turing-agents/registry.json
```

**Why this is the right base for a scalable desktop app:** all logic lives in `core/`. The CLI and the MCP server are thin wrappers over it. A desktop app later is just **one more surface** over the same core — add a `turing serve` localhost JSON API (a few lines over `core`) and point a Tauri/Electron/native UI at it. No rewrite, and everything the desktop app needs is already built and tested via the CLI + MCP.

## Surfaces

- **`cli/turing`** — terminal control. `register · list · status · evolve · pause · resume · dashboard`.
- **`mcp/turing_mcp.py`** — the Claude Cowork/Code extension (MCP server). See [`mcp/SETUP.md`](mcp/SETUP.md). Talk to Claude to manage projects.
- **static HTML dashboard** — `turing dashboard --open` writes `~/.turing-agents/dashboard.html` and opens it. The zero-infra "desktop" view.

## The conductor — autonomous fleet management

Where each project has its own `curator`, the **`conductor`** ([agents/conductor.md](agents/conductor.md)) manages the *whole fleet* from one place. Each tick it refreshes every project's status, surfaces issues, refreshes the dashboard, and triggers an evolve for any project with new session activity — one central daemon instead of one per project.

```bash
turing conduct                       # one fleet tick, status-only (safe)
turing conduct --evolve              # also evolve projects with new activity
app/scripts/install-conductor.sh     # turn on the always-on fleet daemon (opt-in)
# or, in Cowork: "manage my fleet" → the turing_conduct MCP tool
```

It only ever triggers each project's **own** scripts (their safety rules apply), never edits their files, and keeps projects isolated. Pause the whole fleet: `touch ~/.turing-agents/DISABLED`. Digest: `~/.turing-agents/FLEET-LOG.md`.

## Quick start

```bash
# terminal:
app/cli/turing register /path/to/a/turing-agents/project
app/cli/turing list
app/cli/turing dashboard --open

# inside Cowork/Code (recommended): add the MCP extension, then just ask Claude.
#   see app/mcp/SETUP.md
```

Optionally symlink the CLI onto your PATH:
```bash
ln -s "$(pwd)/app/cli/turing" /usr/local/bin/turing
```

## Requirements

Python 3.9+ only (pure standard library — no pip installs). macOS or Linux.

## Relationship to the rest of the repo

- The repo **root** is the per-project *framework* (the runtime that lives in each project).
- **`app/`** is the cross-project *control plane* — installed once, manages many projects via the registry.
- **`platform/`** (on the `platform-alpha` branch) is the heavyweight Go+Postgres+Next.js version — parked for if/when you ever go multi-user / multi-machine. The local `app/` is the chosen initial version.
