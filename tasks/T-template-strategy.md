# T-NNN — <stage> for <org/run>

_Strategy-pipeline task template. One parent task per stage; the quad walks it through the lifecycle. See `.claude/squads.md` → Product-Strategy squad and `docs/evolution/handover-product-strategy-squad-2026-06-22.md`._

| | |
|---|---|
| Status | Backlog / Assigned / In Progress / Blocked / Review / Done / Dropped |
| Assignee | `<stage>-researcher` \| `<stage>-creator` \| `<stage>-reviewer` \| `<stage>-approver` \| @you |
| Opened | YYYY-MM-DD |
| Squad | Product-Strategy (leader: `dispatcher`) |
| Run | `<run>` — the org / pipeline-run id (folder under `artifacts/<run>/`) |
| Stage | `golden-circle` \| `vpc` \| `lean-canvas` \| `north-star` \| `okr` |
| N candidates | 3 (default; configurable 3–5) |
| Artifact dir | `artifacts/<run>/<stage>/` |
| Upstream | the approved `APPROVED.md` of every earlier stage (Stage 1 has none) |

## Goal
Produce an approved `artifacts/<run>/<stage>/APPROVED.md` for this stage that clears the **≥80%** confidence gate and aligns with every upstream `APPROVED.md`.

## Routing (by artifact state — the dispatcher follows this)
- no `research-brief.md` → `<stage>-researcher`
- brief, no `candidates/` → `<stage>-creator`
- candidates, no passing `review-{n}.md` → `<stage>-reviewer`
- passing review (`action: approve_candidate_X`) → `<stage>-approver`
- open `questionnaire-{n}.md` / Blocked → `@you`

## Acceptance criteria
- [ ] `research-brief.md` written with sourced evidence + open questions
- [ ] `N` candidates generated under `candidates/`
- [ ] a `review-{cycle}.md` with the confidence JSON and a single explicit `action`
- [ ] `APPROVED.md` written: weighted ≥ 80 AND `upstream_aligned: true`, one winner, approval record
- [ ] next stage's Backlog task seeded by the Approver (except Stage 5 / OKR — terminal)

## Work log
- YYYY-MM-DD <agent> — <artifact written / verdict / cycle / blocker>

## On done
- [ ] `APPROVED.md` verified against acceptance criteria + upstream alignment
- [ ] Audit line appended (`.claude/memory/audit.jsonl`) by each quad member
- [ ] Reusable rubric/authoring improvement? → harvest back into the relevant `*-rubric` / `*-authoring` skill (B-019)
