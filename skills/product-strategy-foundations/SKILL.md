---
name: product-strategy-foundations
description: >-
  Orientation skill for the product-strategy squad — load this FIRST, before any
  stage-specific skill. Explains the 5-stage methodology pipeline (Golden Circle →
  Value Proposition Canvas → Lean Canvas/MVP → North Star → OKR), what each stage
  consumes and produces, and the "alignment flows downhill" map that says how each
  approved artifact constrains the next. Read it when you are any researcher, creator,
  reviewer, or approver on a strategy stage and need to know where your stage sits in
  the pipeline, what upstream artifacts bind you, and what you must hand downstream.
  Trigger words: product strategy pipeline, golden circle, value proposition canvas,
  lean canvas, north star, OKR, strategy stage, alignment downhill, which stage am I.
---

# Product-strategy foundations (load first)

## When to use this

Every agent in the product-strategy squad loads this skill before doing anything else. It is the map of the whole pipeline. The stage-specific `*-method`, `*-authoring`, and `*-rubric` skills tell you *how to do your stage*; this skill tells you *where your stage sits, what binds it, and what it binds*. If you ever ask "what am I allowed to assume from upstream?" or "what does my output have to make possible?", the answer is here.

Do not use this skill to author or score an artifact — that is the job of the per-stage domain skills. This is orientation only.

## The 5-stage methodology, in one pass

The pipeline takes an org from "why do we exist" to a measurable, traceable OKR set. Five stages, run strictly in order. Each is run by a quad (Researcher → Creator → Reviewer → Approver — see the quad-protocol skills `confidence-scoring`, `human-questionnaire`, `approval-protocol`).

| # | Stage | Methodology (author) | Consumes (upstream) | Produces (`APPROVED.md`) |
|---|---|---|---|---|
| 1 | **Org Golden Circle** | Sinek — Why / How / What | org goals, mission inputs, end-customer signal | One org Golden Circle (Why, How, What) |
| 2 | **Customer Profile + VPC** | Osterwalder — Value Proposition Canvas | Golden Circle | Customer Profile(s) (jobs/pains/gains) + VPC (products, pain relievers, gain creators) with stated fit |
| 3 | **Lean Canvas → MVP** | Maurya — Lean Canvas (9 blocks) | Golden Circle, VPC | Lean Canvas (9 blocks) + a derived MVP definition |
| 4 | **North Star** | North Star Metric + input metrics | Golden Circle, VPC, Lean Canvas/MVP | North Star metric + its input-metric tree |
| 5 | **OKR** | Objectives + Key Results | North Star (+ all above) | OKR set (objectives with measurable key results) traced to the North Star |

Each stage's approved artifact is the next stage's input. Stage N's Backlog task is opened by Stage N-1's Approver, seeded with the upstream `APPROVED.md`. (Source: handover §5, §3 principle 1.)

### What each stage actually answers

- **Stage 1 — Golden Circle.** *Why does this org exist, how is it distinctive, what does it make?* The Why is the belief; the How is the differentiating approach; the What is the concrete offering. This is the root constraint for everything below it.
- **Stage 2 — Customer Profile + VPC.** *Who is the customer and does our value actually fit them?* A Customer Profile names the segment's jobs, pains, and gains. The Value Proposition Canvas maps products/services, pain relievers, and gain creators onto that profile and states the fit.
- **Stage 3 — Lean Canvas → MVP.** *What is the business model, and what is the smallest thing that tests its riskiest assumption?* Nine blocks (problem, customer segments, UVP, solution, channels, revenue, cost, key metrics, unfair advantage), then an MVP scoped riskiest-assumption-first.
- **Stage 4 — North Star.** *What single metric captures the value we deliver to customers, and what inputs drive it?* One leading-indicator metric plus an input-metric tree (see `metric-tree`).
- **Stage 5 — OKR.** *What measurable objectives, over a period, move the North Star?* Objectives with 2–4 key results each, every KR traced back to a North Star input.

## Alignment flows downhill — the constraint map

This is the single most load-bearing idea in the squad (handover §3 principle 5, §4.4): **each approved artifact constrains every artifact below it, and never the reverse.** Downstream stages inherit upstream decisions as fixed boundaries; they may not quietly contradict them. The Approver's core job is to verify alignment against *every* approved upstream artifact, not just its own stage rubric — "a great Lean Canvas that contradicts the Golden Circle fails approval."

```
 Stage 1  GOLDEN CIRCLE  ──── Why/How/What ─────────────────────────────────┐
   (root belief + differentiation + offering)                              │
        │ constrains                                                        │
        ▼                                                                   │
 Stage 2  CUSTOMER PROFILE + VPC                                            │
   profile must serve the Why; value prop must express the How/What        │ each lower
        │ constrains                                                        │ stage must
        ▼                                                                   │ align with
 Stage 3  LEAN CANVAS → MVP                                                 │ ALL of these,
   UVP must restate the value prop; problem/segment must match the profile  │ not just the
        │ constrains                                                        │ one directly
        ▼                                                                   │ above it
 Stage 4  NORTH STAR                                                        │
   must measure the value the VPC promised the profiled customer           │
        │ constrains                                                        │
        ▼                                                                   │
 Stage 5  OKR  ── every KR traces to a North Star input ───────────────────┘
   objectives serve the North Star; the North Star serves the Why
```

Read the map this way:

- **Downhill = binding.** When you work Stage 3, the Stage 1 Golden Circle and the Stage 2 VPC are *givens*. You build within them. You cite them.
- **Uphill = forbidden silently.** If your stage cannot proceed without contradicting an upstream artifact, you have found a real defect upstream — but you do **not** silently override it. You re-open the upstream stage via a board move + audit event (handover §5), or escalate via the human questionnaire. Never patch an upstream artifact from a downstream seat.
- **Transitivity matters.** Stage 5 must align with Stages 1–4, not just Stage 4. An OKR that hits the North Star but betrays the Golden Circle Why fails approval.

## Procedure — orient before you act

1. **Identify your stage and role.** From your agent name (`<stage>-<role>`) and the task's `stage` field, locate your row in the table above. Note what your stage consumes and produces.
2. **Pull every upstream `APPROVED.md`.** Read each one in `artifacts/<run>/<upstream-stage>/APPROVED.md`. These are your hard constraints. If an upstream artifact is missing, the pipeline is out of order — stop and flag it; do not proceed on assumptions.
3. **Restate the binding constraints in one line each.** Before researching/authoring/scoring, write (in your output) the upstream decisions you are bound by — e.g. "Bound by GC Why: '…'; bound by VPC primary segment: '…'." This makes the downhill alignment checkable.
4. **Do your stage work** using the stage-specific skills (`*-method` / `*-authoring` / `*-rubric`) and the shared quad skills.
5. **Check alignment downhill before handing off.** Every output must be traceable up the chain. If you cannot trace it, you have either drifted or found an upstream defect — resolve it explicitly (re-open or escalate), never silently.

## Non-negotiable rules

- **Load this skill first, every stage, every role.** It is the orientation gate. *(Source: handover §7 — `product-strategy-foundations` is "used by every agent (orientation)".)*
- **Treat every approved upstream artifact as a binding constraint, not a suggestion.** Alignment is checked against *all* upstream `APPROVED.md`, not just the immediately prior stage. *(Source: handover §3 principle 5, §4.4 step 2.)*
- **Never silently contradict or edit an upstream artifact from a downstream stage.** A genuine upstream defect is fixed by a logged re-open (board move + audit event) or a human escalation — never an in-place override. *(Source: handover §5: "A stage can also re-open an upstream stage … logged as a board move + audit event, not a silent edit.")*
- **Stages run strictly in order; you may not skip ahead.** Stage N's task is seeded only when Stage N-1 is approved. *(Source: handover §5.)*
- **One pipeline run per `artifacts/<run>/` folder.** Keep multiple orgs / re-runs isolated; never cross-reference another run's artifacts as if they were upstream. *(Source: handover §8 — `artifacts/` layout.)*

## Anti-patterns

- **Skipping orientation because "I know my stage."** Knowing your stage's *method* is not knowing your *constraints*. The upstream artifacts change every run; re-read them every time.
- **Aligning only to the stage directly above.** A Stage 5 OKR that traces cleanly to the North Star but violates the Golden Circle is a failure. Alignment is transitive — check the whole chain.
- **"Fixing" an upstream artifact inline.** Editing the Golden Circle from inside the OKR stage destroys the audit trail and the alignment guarantee. Re-open or escalate instead.
- **Proceeding with a missing upstream artifact.** If Stage 3 starts with no approved VPC, the run is broken. Stop and flag; do not invent the missing input.
- **Using this skill to author content.** It has no rubric and no authoring steps — that lives in the per-stage domain skills. This is the map, not the territory.

## Worked example — orienting as the `lean-canvas-creator` (Stage 3)

Task: `T-301 Lean Canvas for Acme`, stage `lean-canvas`, run `acme`.

1. **Stage/role:** Stage 3, Creator. Consumes Golden Circle + VPC; produces candidate Lean Canvases + MVP definitions.
2. **Pull upstream:** read `artifacts/acme/golden-circle/APPROVED.md` and `artifacts/acme/vpc/APPROVED.md`. Both present.
3. **Restate binding constraints** at the top of each candidate:
   - "Bound by GC Why: *We believe small clinics deserve enterprise-grade scheduling.*"
   - "Bound by GC How: *radically simple, mobile-first.*"
   - "Bound by VPC primary segment: *solo-practitioner clinics*; top pain: *no-show revenue loss*; promised gain creator: *automated reminders.*"
4. **Author** the 9-block candidates (via `lean-canvas-method` / `lean-canvas-authoring`): the UVP block must restate the VPC value prop; the problem/segment blocks must match the profiled customer; the MVP scope must attack the riskiest assumption *within* those constraints.
5. **Check downhill:** a candidate that proposes a "white-glove enterprise onboarding" channel would contradict the "radically simple, mobile-first" How — drop it before handing to the Reviewer, or note the conflict explicitly. The Reviewer and Approver will fail it on upstream alignment otherwise.

Result: every Lean Canvas candidate is visibly traceable up to the VPC and the Golden Circle, so the Reviewer's alignment check (and the Approver's) is a verification, not an investigation.
