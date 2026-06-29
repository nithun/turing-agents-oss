# Turing Agents — framework overview

**Audience:** Developers and builders evaluating whether to adopt Turing Agents for their Claude Code or Cowork projects.

> **Product direction note.** The framework's approved strategy targets a specific customer further along the roadmap: a solo founder building and running a DAO, served by dedicated web3 squads (contract, governance, treasury, community agents). Those squads are committed next-build items — they are not yet built. What exists today is a file-native, self-evolving framework that any developer or small team can adopt; the DAO-specific layer is explicitly planned, not yet available.

---

## What it is

Turing Agents is a self-evolving, team-organized agent layer for Claude Code and Cowork. You drop it into a project and it does two things:

1. **It learns the project.** Every meaningful interaction is captured as a structured log line. When a pattern recurs or a mistake is costly enough, the framework edits itself — adds a lesson, refines an agent definition, builds a reusable skill playbook. All of that happens through normal git commits, so every self-modification is reversible.

2. **It runs agents as teammates.** Work flows through a shared task board. Agents are assignable teammates with defined roles. A squad-leader agent (`dispatcher`) routes board tasks to the right specialist. Recurring routines run as autopilots on a cadence.

The two layers compound: the team gets better at the work as the framework learns what the project needs.

---

## What it is not

- **Not a hosted platform.** Everything is file-native — plain files in your repo, a local registry in `~/.turing-agents/`, a local web server if you want a dashboard. No database, no cloud, no subscription required to run the core framework.
- **Not opinionated about your project.** The framework starts almost empty and grows agents and skills specific to your project's recurring task types. It does not come pre-loaded with domain-specific agents for your field.
- **Not production-hardened for large teams.** It is designed for a single developer or small team using Claude Code or Cowork locally. The multi-project control plane manages a fleet of local projects from one machine.

---

## Core design decisions

### File-native and layered

The interaction log (`interactions.jsonl`), the evolution log (`evolution-log.jsonl`), and the per-agent audit log (`audit.jsonl`) are plain JSON-lines files. They are the source of truth. Any database or richer store is an optional, derived projection on top — never required to run the framework.

This is a deliberate product decision: the no-infrastructure path must always work. The optional multi-store learning layer (the MDLP add-on) exists as an opt-in that activates only when there is real data to justify it.

### The always-on daemon is opt-in

The framework includes a background daemon (a launchd agent on macOS) that runs the curator headless on a schedule — profiling, digesting sessions, triggering retrospectives — even while you are away. Because this runs Claude with relaxed permissions and commits to your repo autonomously, enabling it is an explicit user decision. The core framework works without it; sessions are digested at session end by the curator running in-session.

### Every self-edit is a git commit

The framework never modifies itself silently. Every change — a new lesson, a refined agent, a built skill — lands as one atomic git commit with the message `evolve: <what> — <why>`. The `EVOLUTION-LOG.md` file and `.claude/memory/evolution-log.jsonl` maintain a human-readable and machine-readable record of what changed and why. Anything can be reverted.

### INVARIANTS fences

Each agent definition has a protected `## INVARIANTS (do not edit)` section. No agent — including the retrospective agent that drives self-improvement — may edit inside any fence. To change an invariant, the user files a task explicitly.

---

## The agent roster (as of v0.3.0)

**Framework squad** — led by `curator`, which runs the self-improvement cycle:

| Agent | What it does |
|---|---|
| `curator` | Watches all sessions, runs profile → reflect → evolve, writes your daily digest |
| `scout` | Deep-profiles the project into `project-profile.md`; proposes first skills and agents |
| `retrospective` | Extracts lessons from the interaction log, classifies evolution outcomes, invokes the smiths |
| `skill-smith` | Authors and refines `skills/<topic>/SKILL.md` playbook files |
| `agent-smith` | Authors and refines `.claude/agents/<name>.md` specialist definitions |
| `plugin-researcher` | Finds MCP plugins and connectors that agents need; links them to the right agents |
| `course-corrector` | When the user reports "we're going in the wrong direction" — runs a questionnaire, then corrective evolution |

**Project squad** — led by `dispatcher`, which routes board tasks to domain specialists. The specialists are built by `agent-smith` as your project's recurring task types emerge.

---

## The control plane (`app/`)

For managing more than one Turing Agents project from a single machine, the `app/` control plane provides:

- A CLI (`turing register`, `turing list`, `turing serve`, `turing task …`)
- A live browser dashboard (`turing serve --open`) that reflects file changes in real time
- An MCP extension for Claude Cowork (`claude mcp add … turing_mcp.py`) so you can manage your fleet by talking to Claude in any session

The control plane is pure Python standard library — no additional dependencies to install for the core functionality.

---

## Testing

The framework ships a test suite (`pytest`, 158 tests, approximately 88% coverage on the control-plane core, measured locally on Python 3.14). Tests are hermetic — no test touches your real `~/.turing-agents` registry or invokes `claude`. CI on the remote is not yet enabled (a workflow was staged locally but requires a `workflow` gh scope to push); the coverage figure is a locally-measured result, not an enforced CI floor.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
bash scripts/test.sh --cov
```

---

## What is early or unproven

Being honest about what is not yet mature:

- **The documentation squad** (`chronicler`, `docs-writer`, `docs-reviewer`, `marketing-writer`) was built during the project's history but has not yet produced a verified artifact through the full writer → reviewer → publish pipeline. This page was written by `docs-writer` on its first real run.
- **The always-on daemon** has been verified working on one machine (macOS, one confirmed live run), but has not been tested across a variety of macOS environments or on Linux.
- **The optional multi-store learning layer (MDLP)** has demonstrated a real learning signal on a constructed gap in a controlled experiment. It has not yet been activated by organic project data from real use — the evidence gate that would justify building further is documented as an open condition in the project backlog.
- **The product-strategy pipeline** (a 20-agent, 5-stage pipeline: Golden Circle → Customer Profile → Lean Canvas → North Star → OKR) has been run on the project itself in a dogfood pass. It has not been run by a third-party user on their project.
- **`patterns.md` is intentionally empty.** No canonical idiom has been promoted to a `P-NNN` pattern yet — the bar (same idiom recurring three or more times, extracted by the retrospective) has not been met.

---

## Getting started

See `docs/GETTING-STARTED.md` in the repo for a 5-minute path from zero to a live dashboard showing your projects and task board.

If you want to understand how the self-evolving loop works in practice — the failures, the structural fixes, the lessons that are now rules — read the [lessons from building](lessons-from-building.md) page.
