---
name: control-plane-feature
description: How to add a feature to the Turing Agents control plane (core → serve → dashboard → MCP → tests) consistently and bundle-safely. Read before implementing any board/fleet/issue feature.
---

# Skill: adding a control-plane feature

The control plane is **file-native** (markdown + jsonl, **no database**) with one engine and several thin surfaces. A feature touches the same five layers in the same order every time. Follow this so the `.app` bundle, the browser UI, and the MCP host all stay consistent.

## The five layers (edit in this order)

1. **`app/core/turing_core.py`** — the engine + data model. Parse/render the file-native store (BOARD.md, jsonl), and the action functions (`task_*`, `project_*`). This is the single source of truth; every surface calls it.
2. **`app/core/serve.py`** — HTTP endpoints (`GET/POST /api/...`). Thin: parse body → call a `core.*` function → JSON. Board actions resolve `e = core.find(body["project"])` then act. Catch `(KeyError, ValueError, OSError)` → 400.
3. **`app/core/dashboard.html`** — the SPA (one file, **ES5-style** `var`/`function`, no build step). Add a `viewX()` (+ NAV/TITLES/VIEWS entries for a new view), render from the global `M` model, wire actions via **`data-*` attributes** added to the document click delegator's `closest(...)` selector, and use **`toast(msg, isErr)`** for action feedback. Guard server-only actions with `if(SERVE){...}`.
4. **`app/mcp/turing_mcp.py`** — add a tool def (in the tools list) + a handler branch. Keep the in-process count test (`test_mcp.py`) in sync.
5. **Tests** — `tests/test_core.py` (engine round-trip + backward-compat), `tests/test_serve.py` (endpoint), `tests/test_mcp.py` (tool). Mirror existing test style; use the `turing_home` + `make_project` fixtures.

## Hard rules (these have bitten us — don't repeat)

- **`encoding="utf-8"` on EVERY `read_text()`/`open()`** that reads non-ASCII. The packaged `.app` runs under an **ASCII locale** → unguarded reads crash `UnicodeDecodeError`. (The bundle also sets `PYTHONUTF8=1`, but never rely on it — be explicit.)
- **`app/` NEVER imports `mdlp`.** The bridge is file-native (read the `.claude/memory/*.json` mdlp writes) or shell-out. A test enforces this.
- **Backward-compatible parsing.** When you extend a file format (e.g. add board columns), the parser must still read old files (default missing fields).
- **Never edit inside an `## INVARIANTS (do not edit)` fence** in any agent file.
- **File-native only** — persist to markdown/jsonl under the project (`tasks/`, `.claude/memory/`), never a DB. Log state changes to `.claude/memory/audit.jsonl` via `_log_transition`-style append.
- **Single-user, Claude-deep** — no multi-user/auth/multi-provider assumptions.

## Dashboard wiring recipe

- New view: add `{id,l,icon}` to `NAV`, an entry to `TITLES`, `viewX:viewX` to `VIEWS`, and a `function viewX(){...}` returning an HTML string from `M`.
- New action: render a button with `data-myact="..."`; add `[data-myact]` to the delegator's `closest("...")` list; add `if(t.dataset.myact)return myAction(...)`. For inputs/checkboxes use the `document.addEventListener("change", ...)` block.
- Fetch pattern: `fetch("/api/...",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...})}).then(r=>r.json()).then(res=>{toast(res.ok?"ok":(res.error||"Failed"),!res.ok);setTimeout(refresh,200);})`.

## Verify before done

- `.venv/bin/python -m pytest -q` (full suite) **and** `cd mdlp && ../.venv/bin/python -m pytest -q` — both green.
- `node --check` the dashboard `<script>` (extract it, replace `/*__MODEL__*/null` with `({})`).
- Commit one feature per commit: `feat(<area>): <what>` + `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`.
