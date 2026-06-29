# Lessons from building Turing Agents

**Audience:** Developers and researchers building or evaluating self-evolving agent systems.

> **Product direction note.** These lessons were won while building a general-purpose, developer-facing framework. The approved product direction extends that foundation toward a specific long-term customer: a solo founder building and running a DAO. The dedicated web3 squads that serve that customer (contract, governance, treasury, community agents) are planned, not yet built. The lessons here apply to the framework as it exists today.

These are the hard-won operational lessons we extracted while building Turing Agents from scratch. Each one came from a real failure or a pattern that recurred until it hurt enough to formalize. They are not aspirational principles — they are rules the framework now enforces in code, tests, or procedure.

---

## 1. Profile continuously, not at session end

**The rule:** Update your project understanding as a small inline delta after each meaningful interaction — a new tech choice, a convention discovered, a correction to something you believed. Never defer it to "after the session" or "when we do a deep scan."

**What taught it:** We designed profiling as a deferred "first activity" event — sensible in theory, broken in practice. The project sat `UNPROFILED` for eight self-improvement cycles. During those eight evolutions, the framework was improving itself without knowing what it was improving *for*. The fix was structural: split the expensive deep-scan from a cheap, per-interaction delta, and wire the delta into the session itself rather than leaving it to a batched step.

**How the framework encodes it:** `triage.sh` runs automatically (via a shell hook) after every interaction and writes `reprofile_due = true` once enough new interactions have accumulated. The resolver is still `scout` (the deep-profiler), but the trigger is now deterministic, not remembered.

---

## 2. Verify the artifact before closing the session

**The rule:** When you build something — an agent, a script, a CLI command, a tool — run it in the same session you built it. Never mark it done unverified.

**What taught it:** In a wave of five consecutive capability builds, we tracked which ones were verified in-session. The ones that were not shipped blind, and the blind ones were the ones that surfaced problems later — at higher cost. One notable miss: a rubric reviewer had a JSON-key mismatch that only a per-stage verification caught; a non-verified build would have shipped silently broken behavior.

**How the framework encodes it:** The `L-008` lesson is in `lessons.md`, which every agent reads before non-trivial work. The build→verify→commit discipline is also the close condition for every backlog task with a verifiable artifact.

---

## 3. Evidence over momentum — expand only on evidence

**The rule:** Add a new agent, skill, or piece of tooling only when a pattern has recurred at least three times, or a single mistake was costly enough to never want again. Building because it feels productive is the failure mode, not the goal.

**What taught it:** In the early phases, we had several patterns appear twice — bash compatibility quirks, a pattern for how scaffold installs settings files, a "honesty gate before tagging" reflex. Each time, we logged the observation and waited for a third recurrence before promoting to a formal rule. None of them reached it on their own schedule; the ones that did earn formalization did so naturally, through real work, not through enthusiasm.

**How the framework encodes it:** `circuit-breaker.json` has a `thresholds` block that tracks revert/ineffective rates per lane (skills, agents, memory) and pauses automated self-edits if the quality signal degrades. The `retrospective` agent reads the evidence gate before promoting any pattern. The `patterns.md` file is intentionally empty — as of this writing, no `P-NNN` pattern has been promoted, because the bar has not been met in a way the retrospective chose to canonicalize.

---

## 4. Park, don't silently drop

**The rule:** When a feature proves too heavy or too premature, move it to a branch and record why in the backlog with an explicit `deferred` or `dropped` status. Never quietly abandon scope.

**What taught it:** This pattern recurred three times in quick succession: a Docker/Postgres control plane was too heavy for a single-user local tool; a large platform approach was parked on a branch; heavyweight autopilots were deferred. In each case, the right answer was the same: lean version ships on `main`, heavy version sits on a named branch with a documented revival trigger. The third recurrence made it a rule.

**How the framework encodes it:** `docs/evolution/backlog.md` has a lifecycle (`queued → in-progress → done | dropped | deferred`) for every proposed change. A `deferred` item carries an explicit revival condition. `BOARD.md` has a `Dropped` column for tasks that are explicitly not happening — every drop has a reason.

---

## 5. Adopt concepts, not infrastructure

**The rule:** When you study a reference system — an existing framework, a competitor, an open-source project — extract the behavioral patterns (task lifecycle, skill compounding, team profiles, review workflows). Do not copy its infrastructure choices.

**What taught it:** We studied several reference systems while building Turing Agents. Each time, the temptation was to replicate the stack. Each time, the actual value was in the *shape* of the behavior — how tasks moved through a lifecycle, how skills compounded over time, how a team organized around recurring work types. The file-native, no-database-required design is a direct consequence of this discipline. The underlying learning infrastructure (the optional multi-store layer) was built only after the core behavior was proven — and it remains opt-in.

**How the framework encodes it:** `L-011` is the codified form: "adopt behavioral patterns, never infrastructure choices." The layered architecture (file-native canonical, optional store hybrid as an add-on) is `L-010`. The optional layer's evidence gate is explicit: it does not activate without real transition data from real project use.

---

## 6. Use orchestrated adversarial review for multi-phase builds

**The rule:** For any build wave with multiple phases, run each phase as: builder → two independent reviewers → fixer → verify → commit. Do not let a single builder ship across multiple phases without a review pass.

**What taught it:** We ran an eight-phase feature build — closing a list of parity gaps in the control plane — using this structure. Adversarial review caught a real bug in every single one of the eight phases: encoding crashes, missing state guards, unwired logic, timezone-aware crashes, false-positive mention detection, a server error when an optional tool was not installed. A single-builder approach would have shipped all eight.

Two specific failure modes that also appeared: passing the build spec via command-line args caused it to arrive undefined in two of eight phases — the fix is to embed the spec in the workflow script body. Builders that operate on live data can destroy it — the fix is to run builders on temporary fixtures, never the live board.

**How the framework encodes it:** `L-016` captures both the adversarial structure and the two safety rules. The `skills/control-plane-feature/` playbook documents the workflow in reusable form.

---

## 7. Validate against the real runtime environment

**The rule:** When you claim a feature "works" or "measures X," validate against the actual runtime environment and real data — not just unit tests, synthetic fixtures, or a source-run in your terminal.

**What taught it:** Three separate incidents, each revealing a class of bug that the test suite missed:

- A packaged macOS app bundle runs under an ASCII locale. Every file read that did not specify `encoding='utf-8'` crashed. Source-run masked this because the development shell inherits a UTF-8 locale. Every page returned a 500 until the encoding was fixed.
- A synthetic learning domain was marked with a claim that "the learning loop measures truth." It did not — it ran a baked formula on constructed data, not a real held-out corpus. The label was corrected before tagging.
- Running against real infrastructure (rather than hermetic test fixtures) found three bugs that fixtures could not: a non-idempotent insert, a URI format mismatch, and a missing driver. All three were invisible until real infra ran.

**How the framework encodes it:** `L-017` covers all three recurrences. The test suite (158 tests) distinguishes hermetic unit tests from integration tests that require real infrastructure, and the build journal records which validation path was used for each capability claim.

---

## 8. Every self-edit is a git commit

**The rule:** Each time the framework modifies itself — adds a lesson, refines an agent, builds a skill — it does so in one atomic git commit with the message `evolve: <what> — <why>`. There are no silent self-modifications.

**What taught it:** This was a design rule from the start, not a lesson extracted from failure — because the failure it prevents (an unauditable self-modifying system) was obvious enough not to need experiencing. The rule is what makes a self-evolving system recoverable: anything the framework does can be `git revert`-ed. The evolution log (`EVOLUTION-LOG.md` + `.claude/memory/evolution-log.jsonl`) is a readable record of what changed and why, maintained alongside the git history.

**What is true now:** The framework has made 35 logged self-modifications across its history. Each one is a git commit. None has needed a revert — but the mechanism is there and tested.

---

## 9. INVARIANTS are sacred

**The rule:** Each agent has a protected `## INVARIANTS (do not edit)` fence in its definition file. No agent — including the retrospective agent that drives self-improvement — may edit inside any fence. To change an invariant, file a task for the user.

**What taught it:** A self-evolving system has a specific failure mode: it over-generalizes and rewrites its own constraints. The INVARIANTS fence is the hard boundary between "things that evolve from evidence" and "things the human decided." It is not enforced by a technical lock — it is enforced by every agent's definition including the rule, and by the retrospective's own INVARIANTS fence including the same prohibition. The design has held through the full build history without a violation.

---

## 10. Headless daemons need explicit authentication

**The rule:** A background agent running headless cannot read credentials from the user's login keychain. Wire authentication explicitly — a private environment file sourced at startup — and verify by checking for successful output, not merely that the job is loaded.

**What taught it:** The always-on background daemon reported "enabled" for approximately three days while silently failing every run with an authentication error. The root cause: the system's credential store is inaccessible to background processes that do not inherit the interactive session's environment. The loaded job appeared healthy in every status check. The actual failure was only visible in the daemon's log file, where every run showed an authentication rejection. The fix is an explicit private credential file sourced at daemon startup, and a verification step that checks for a "framework evolved" log line — not just that the job is loaded.

**How the framework encodes it:** `L-013` is the lesson. `scripts/evolve.sh` sources `~/.turing-agents/daemon.env` (which the user creates with appropriate permissions) and logs an explicit warning when the credential is absent. The `skills/daemon-auth/SKILL.md` playbook documents the setup end-to-end.

---

## 11. Compose, never clobber

**The rule:** When grafting a framework into an existing project, every scaffold operation must check whether the target file already exists before writing. Never overwrite a file the project already owns.

**What taught it:** Grafting the framework into a project that already had its own established conventions, the scaffold routine unconditionally overwrote the project's main configuration file. That file contained non-negotiable conventions specific to that project. The bug was caught before it destroyed anything — the overwrite was to a file that had been read and understood — and fixed atomically with a regression test. The correct behavior was already in place for one other file type (settings); the fix was extending it uniformly.

**What is not yet formalized:** This incident has a fix commit and an interaction record, but has not yet been promoted to a numbered lesson in `lessons.md`. The next retrospective run is the natural place for it to land.

---

## The broader pattern

Across all of these: the framework learned more from structural failures — things that stayed broken for a long time because no alert fired — than from point failures. The `UNPROFILED` lapse lasted eight evolutions. The daemon 401 lasted three days. The synthetic learning claim persisted until a honesty review before a release tag. In each case, the fix was not a patch but a structural change that made the failure class impossible to hide.

---

!!! note "Status of these lessons"
    These lessons are drawn from the project's verified build history (interactions IX-001 through IX-062, evolution log EV-001 through EV-035, lessons L-001 through L-017). The documentation squad itself — the agent that wrote this page — is newly built and unproven at first publish; treat this page as a first draft subject to the same verification discipline the lessons describe.
