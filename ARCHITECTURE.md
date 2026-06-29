# Turing Agents — architecture (which does what)

Turing Agents has **two layers** plus an **optional third**. They look similar in places (two daemons, two "task" tools, two "overseer" agents) — this page is the canonical map so nothing is ambiguous.

## The layers

```
┌─ Layer 1: PER-PROJECT FRAMEWORK (the runtime — lives inside every project) ─┐
│  .claude/agents/*  ·  .claude/memory/*  ·  scripts/*  ·  CLAUDE.md           │
│  Self-evolving: profile → reflect → evolve. Pure files + bash. Pulled per   │
│  project (the v0.x tags). Canonical, required, no dependencies.             │
└─────────────────────────────────────────────────────────────────────────────┘
                              ▲ reads files, triggers each project's own scripts
┌─ Layer 2: CONTROL PLANE (app/ — installed ONCE, manages MANY projects) ──────┐
│  app/core (engine) · app/cli/turing · app/mcp (Cowork extension) · conductor │
│  Cross-project: a registry + a fleet overseer. Python stdlib. Optional —     │
│  a project works fully without it.                                          │
└─────────────────────────────────────────────────────────────────────────────┘
┌─ Layer 3 (OPTIONAL, derived): MDLP ANALYTICS — never required (L-010) ───────┐
│  5-store hybrid projecting the file logs into probabilistic learning state.  │
│  Opt-in, evidence-gated, rebuildable from the canonical files. Not built.    │
└─────────────────────────────────────────────────────────────────────────────┘
```

## The look-alikes, disambiguated

| Concept | Layer 1 (per-project) | Layer 2 (control plane) |
|---|---|---|
| **Overseer agent** | **`curator`** — evolves ONE project | **`conductor`** — manages the FLEET; only *triggers* each project's curator, never does its work |
| **Daemon** | `scripts/evolve.sh` (launchd, per project) — runs the curator | `app/scripts/conduct.sh` (launchd, one) — runs the conductor, which invokes each project's `evolve.sh` |
| **Task tool** | `scripts/task.sh` — quick add/list on THIS project's board | `turing task …` / `app/core.task_*` — full lifecycle on ANY registered project's board, logs transition events |
| **Agents location** | `.claude/agents/*.md` (8, copied into each project) | `app/agents/conductor.md` (1, control-plane only) |

**Rule of thumb:** inside a single project, you use Layer 1 (curator, `scripts/`). To see/steer many projects at once, you use Layer 2 (conductor, `turing`). Layer 2 never reaches *into* a project's internals — it only reads files and starts the project's own scripts. Isolation is preserved.

## Canonical source of truth

The **file logs** (`.claude/memory/interactions.jsonl`, `audit.jsonl`, `evolution-log.jsonl`) are canonical everywhere. Every other store (the control-plane registry, the dashboard, and any future MDLP database) is a **derived projection**, rebuildable from them. That's the layered identity (L-010): file-native is required; everything else is optional on top.

## Versioning

See `CHANGELOG.md` → "Versioning policy". Short version: `v0.1.0`/`v0.2.0` were framework-only tags; from `v0.3.0` a tag is the full product (framework + control plane); `main` is `0.3.0-dev`.
