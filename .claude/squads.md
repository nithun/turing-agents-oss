# Squads — who does what

The squad registry the `dispatcher` (squad leader) routes by. A squad is a group of teammates (agents) led by a leader that delegates. Keep routing to the **narrowest fitting specialist**; if none fits, the dispatcher assigns `@you` or asks `agent-smith` to build the missing teammate.

## Framework squad (the meta-team — present from day one)

Leader: `curator` · Members:

| Task type | Teammate |
|---|---|
| Profile / understand the project | `scout` |
| Write a reusable playbook | `skill-smith` |
| Build a new specialist agent | `agent-smith` |
| Find external tools / connectors | `plugin-researcher` |
| Extract lessons / self-improve | `retrospective` |
| Diagnose drift / re-steer | `course-corrector` |

## Project squad (grows as the project does)

Leader: `dispatcher`

### Product-Strategy squad — the project-setup pipeline (added 2026-06-22)

The first project squad: a **5-stage pipeline** that takes an org from "why do we exist" to a measurable OKR set. Each stage is run by a **quad** (Researcher → Creator → Reviewer → Approver). This pipeline is **project setup** — it runs *before* any development / marketing / execution squad. Spec: `docs/evolution/handover-product-strategy-squad-2026-06-22.md`.

| Stage | Researcher | Creator | Reviewer | Approver |
|---|---|---|---|---|
| 1 · Org Golden Circle | `golden-circle-researcher` | `golden-circle-creator` | `golden-circle-reviewer` | `golden-circle-approver` |
| 2 · Customer Profile + VPC | `vpc-researcher` | `vpc-creator` | `vpc-reviewer` | `vpc-approver` |
| 3 · Lean Canvas → MVP | `lean-canvas-researcher` | `lean-canvas-creator` | `lean-canvas-reviewer` | `lean-canvas-approver` |
| 4 · North Star | `north-star-researcher` | `north-star-creator` | `north-star-reviewer` | `north-star-approver` |
| 5 · OKR | `okr-researcher` | `okr-creator` | `okr-reviewer` | `okr-approver` |

**Routing rule — route by artifact state, per stage.** For a `<stage>` task, look under `artifacts/<run>/<stage>/`:
- no `research-brief.md` → `<stage>-researcher`
- brief but no `candidates/` → `<stage>-creator`
- candidates but no passing `review-{n}.md` → `<stage>-reviewer`
- a passing review (`action: approve_candidate_X`) → `<stage>-approver`
- an open `questionnaire-{n}.md` / row Blocked → `@you` (answer, then resume at creator, or researcher if the gap is factual)

Stages run in order; each Approver writes `APPROVED.md` and seeds the **next** stage's Backlog task on Done. Alignment flows downhill — every Approver checks its artifact against *all* upstream `APPROVED.md`.

### Dev squad — general implementation (added 2026-06-25)

The execution squad for routine engineering work. Led by the `dispatcher`; one general-purpose member, `developer`, who takes a single well-scoped task and implements it end-to-end with tests. The `code-reviewer` agent (when present) reviews the change in the Review column.

| Task type | Teammate |
|---|---|
| General coding / dev / bugfix / refactor | `developer` |
| Review a change | `code-reviewer` (if present) |
| Chronicle a build / write the build journal | `chronicler` |
| Write public how-to / reference docs | `docs-writer` |
| Review staged docs/marketing before publish | `docs-reviewer` |
| Write a case study / launch / "built-with" story | `marketing-writer` |

**Routing rule — coding work goes to `developer`.** A Backlog task that is a concrete implementation job — build/extend a feature, fix a bug, refactor existing code, write a script — routes to `developer` unless a narrower specialist already covers that exact task type. Keep it MVP: one `developer` handles general engineering; `agent-smith` only adds a more specific dev specialist when a particular kind of coding task recurs (≥3×).

### Other specialists

_`agent-smith` adds further specialists here as other recurring project task-types appear (e.g. a future marketing or data squad)._

**Documentation squad (built; UNPROVEN until pet #1).** A lean pipeline, routed by artifact state like the strategy quad:

```
chronicler ──► docs-writer (researcher-writer) ──► docs-reviewer (independent gate) ──► [human-run publish]
   (sourced       marketing-writer (researcher-     (accuracy · no-overclaim · no-leak ·
   build journal)  writer, outward research)         alignment · mkdocs --strict)
```

- `chronicler` → honest sourced build journal (`docs/build-journal/`).
- `docs-writer` → public how-to/reference; researches the live code + RUNS examples before/while writing; stages to `guide/_drafts/`.
- `marketing-writer` → case studies/launch; researches the market (web) + sources every product claim; leads with the Why.
- `docs-reviewer` → independent second honesty gate; approve/iterate; never rewrites, never publishes.
- All carry `serves:` (tie to the strategic spine) and align to `artifacts/<project>/{golden-circle,north-star,okr}/APPROVED.md`. Publish is a human-run, confirm-gated script — no agent deploys.

These are built ahead of the pet-project evidence (user-directed, as imminent-use tooling); they are **unproven until pet #1 exercises them**.

| Task type | Teammate |
|---|---|
| _e.g. "review a change"_ | _(none yet — assign @you or have agent-smith build it)_ |

---

_How the project squad grows: when the same kind of task recurs (≥3×), `retrospective`/`curator` has `agent-smith` build a specialist for it, and adds the row here. Until then the dispatcher routes that task type to `@you`. This is evidence-gated team growth — no specialist exists until real work needs it._
