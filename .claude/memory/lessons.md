# Lessons learned

Project-specific rules accumulated across sessions. Every agent reads this at the start of any non-trivial task and applies the relevant rules as a checklist.

## Editing rules — APPEND-AND-SUPERSEDE ONLY
- **Never reword or delete a lesson body.** Past lessons are historical record.
- **Supersede** via a new entry whose last line is `Supersedes: L-NNN`. Both stay; the newer wins.
- Maintained by the `retrospective` agent. Format: a one-liner with an `L-NNN` id and a source citation.

---

## Framework operation (seeded with the install; supersede as the project teaches better)
- L-001 — Read `project-profile.md` → `lessons.md` → `patterns.md` → matching skill BEFORE doing real work. *Source: framework design.*
- L-002 — Reflect AFTER every meaningful task: append one line to `interactions.jsonl` (`scripts/capture.sh`). *Source: framework design.*
- L-003 — Expand the framework on **evidence, not momentum**: a pattern recurred ≥3× or one mistake was costly. *Source: framework design.*
- L-004 — Every self-edit is one atomic git commit (`evolve: <what> — <why>`). The revert safety net. *Source: framework design.*
- L-005 — No agent edits inside any `## INVARIANTS` fence. To change an invariant, file a task for the user. *Source: framework design.*
- L-006 — When memory conflicts with the user's request, surface the conflict before acting. *Source: framework design.*
