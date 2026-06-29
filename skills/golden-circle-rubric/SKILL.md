---
name: golden-circle-rubric
description: >-
  The scoring rubric the golden-circle-reviewer and golden-circle-approver use to judge
  candidate Golden Circles — the four criteria (clarity, customer_fit, differentiation,
  evidence), their weights summing to 100, and what each 0-100 band means per criterion.
  This rubric is literally the golden-circle-authoring checklist turned into scored
  criteria; it supplies the per-criterion keys the Reviewer feeds to confidence-scoring
  and the upstream-alignment note the Approver needs. Load this when you are the
  golden-circle-reviewer scoring candidates or the golden-circle-approver gating at >=80.
  Trigger words: golden circle rubric, score a golden circle, why how what scoring,
  Stage 1 review criteria, golden circle confidence.
---

# Golden Circle rubric (the Reviewer/Approver scoring standard)

This is the measuring stick for Stage 1. The **golden-circle-reviewer** scores each
candidate's four criteria with it, then feeds the per-criterion numbers into
[[confidence-scoring]] (which does the weighted math, the upstream-alignment gate, and
the approve/iterate/escalate decision). The **golden-circle-approver** uses it to confirm
the winning candidate clears the gate before applying [[approval-protocol]].

This rubric **is** the [[golden-circle-authoring]] checklist, scored. Each criterion is
one checklist section turned into a 0-100 band. Keep the two skills in sync: if a
criterion changes here, the authoring checklist item changes too, and vice versa
(handover §7 pattern note).

## When to use this

Use it when you are the `golden-circle-reviewer` and have N candidate Golden Circles to
score, or the `golden-circle-approver` confirming the top candidate. It defines the
`criteria` keys, the weights, and the band anchors; the *mechanics* of scoring (the JSON
schema, the gate, the iteration cap) live in [[confidence-scoring]] — don't duplicate
them, reference them.

Stage 1 is the **root stage**, so there is **no upstream `APPROVED.md`** to align to:
`upstream_aligned` is trivially `true` here. (Every later stage's rubric does carry a
real upstream-alignment check; Golden Circle is the one that doesn't, because nothing
precedes it. See [[product-strategy-foundations]].)

## The four criteria and their weights

Weights sum to **100** (= 1.0 for the [[confidence-scoring]] weighted average). They are
weighted by how much each property determines whether the Golden Circle is *usable as the
root constraint for the whole pipeline*: customer-rootedness is weighted highest because a
Why that doesn't resonate with a real customer poisons every downstream stage.

| Criterion | Key | Weight | What it scores (the authoring checklist item) |
|---|---|---|---|
| Clarity & inside-out coherence | `clarity` | **25** | Why is a true belief (not a What/profit); Why→How→What reads as one coherent causal sentence; each ring is one clear idea. |
| Customer fit & resonance | `customer_fit` | **30** | The Why connects to a real end-customer belief/pain/aspiration, traceable to the brief; a target customer would say "that's me." |
| Differentiation | `differentiation` | **25** | The How distinguishes this org from others who make the same What; a competitor couldn't sign the same How; the distinction is true, not just asserted. |
| Evidence & authenticity | `evidence` | **20** | Every Why/How claim is cited to org/customer signal or flagged `[ASSUMPTION]`; the Why/How are authentic to what the org actually is and does. |

These are exactly the keys [[confidence-scoring]] expects in its `criteria` object for
`"stage": "golden-circle"` (`clarity`, `customer_fit`, `differentiation`, `evidence`) and
the exact weights its worked example uses (0.25 / 0.30 / 0.25 / 0.20).

## Per-criterion band anchors (0-100)

Score each criterion **in isolation** (avoid halo scoring — [[confidence-scoring]]
anti-patterns), using these criterion-specific anchors on top of the generic bands
(90-100 exemplary, 80-89 strong/ready, 65-79 workable gap, 40-64 significant weakness,
0-39 fails).

### `clarity` (25)
- **90-100** — Why is unmistakably a belief; the inside-out sentence reads perfectly; each
  ring is one sharp idea.
- **80-89** — Coherent and clearly a belief; minor wording polish only.
- **65-79** — Mostly coherent but the inside-out sentence strains, OR a ring is doing two
  jobs at once.
- **40-64** — Why is partly a What, or the rings don't causally connect.
- **0-39** — Why is a What/feature/profit statement; rings are decorative, not causal.

### `customer_fit` (30)
- **90-100** — Why is rooted in a specific, brief-evidenced customer belief/pain a target
  customer would claim as their own.
- **80-89** — Clearly customer-rooted; the link to the brief's customer signal is present
  if slightly indirect.
- **65-79** — Plausibly customer-relevant but the connection is asserted, not traced to
  the brief.
- **40-64** — Mostly internal/org-centric; a customer wouldn't see themselves in it.
- **0-39** — Purely internal ego/aspiration; no customer in the Why at all.

### `differentiation` (25)
- **90-100** — The How is sharply distinctive and true; no competitor could sign it
  unchanged.
- **80-89** — Clearly differentiated; one element is somewhat common but the whole is
  distinctive.
- **65-79** — Some distinctiveness, but a competitor could plausibly claim much of the
  same How.
- **40-64** — Largely generic How ("passion, quality, customer focus"); little real
  distinction.
- **0-39** — Entirely generic, or differentiation is claimed only at the What/feature
  level.

### `evidence` (20)
- **90-100** — Every Why/How claim is cited or explicitly flagged `[ASSUMPTION]`; the
  authenticity is well-grounded in org history/behavior.
- **80-89** — Well-sourced overall; one or two minor claims could be tighter.
- **65-79** — Mixed — key claims sourced, but several are unsupported and unflagged.
- **40-64** — Mostly unsourced assertions; authenticity is asserted, not shown.
- **0-39** — No sourcing; reads as aspirational fiction; or claims contradict the brief.

## Procedure (Reviewer)

```
1. Load golden-circle-authoring (the checklist) + confidence-scoring (the math/schema) + the research brief.
2. For each candidate-{i}.md, score the four criteria 0-100 using the band anchors above; note one concrete reason per sub-score.
3. upstream_aligned = true (Stage 1 is root — no upstream to contradict). Say so in rationale.
4. Hand the per-criterion numbers + weights (25/30/25/20) to confidence-scoring, which computes `weighted` and the action.
5. Write artifacts/<run>/golden-circle/review-{cycle}.md: the confidence-scoring JSON block + prose reasons + named iterate deltas.
6. needs_human? (e.g. brief lacks the customer signal to judge customer_fit, or the org's Why is genuinely contested) → emit human-questionnaire, route to Blocked/@you.
```

## Procedure (Approver)

```
1. Read the winning candidate, the review JSON, and (for Stage 1) confirm there is no upstream to align to.
2. Confirm weighted >= 80 AND upstream_aligned (trivially true here).
3. Run an independent read: does this Golden Circle ACTUALLY work as the root constraint the whole pipeline will inherit? (It will bind every downstream stage — a weak Why poisons Stage 2-5.)
4. If yes → apply approval-protocol: write APPROVED.md, append the approval record, mark Done, seed the Stage 2 (VPC) Backlog task with this Golden Circle.
5. If no → send back per approval-protocol (Reviewer for a scoring miss, Creator for a content miss, human for a strategic conflict).
```

## Non-negotiable rules

- **Use exactly these four criteria and weights** — `clarity 25`, `customer_fit 30`,
  `differentiation 25`, `evidence 20` (sum 100). They match the [[confidence-scoring]]
  schema's `criteria` keys for `golden-circle`. *(Source: handover §4.2 example schema;
  §6 Stage-1 reviewer criteria.)*
- **The rubric mirrors the authoring checklist.** Every criterion = one
  [[golden-circle-authoring]] checklist section. Don't score anything the authoring
  standard didn't ask for. *(Source: handover §7 pattern note.)*
- **Score each criterion in isolation**, with a one-line reason; let
  [[confidence-scoring]] do the weighted average. Don't eyeball a single overall number.
  *(Source: [[confidence-scoring]] — no halo scoring; every sub-score needs a reason.)*
- **`customer_fit` is weighted highest (30)** because a Why that doesn't resonate with a
  real customer fails the whole downstream pipeline. Weight it accordingly; don't let a
  clever-but-internal Why pass on `clarity` alone. *(Source: [[golden-circle-theory]]
  customer-rootedness; handover §3 principle 5 — alignment flows downhill from Stage 1.)*
- **Stage 1 `upstream_aligned` is trivially true** (root stage) — but say so explicitly in
  the rationale; never omit the field. *(Source: [[product-strategy-foundations]] —
  Golden Circle is the root.)*
- **The gate is 80 and the iteration cap is 3** — owned by [[confidence-scoring]], not
  re-defined here. *(Source: handover §4.2.)*

## Anti-patterns

- **Re-deriving the criteria.** If you invent your own criteria, the
  [[confidence-scoring]] JSON keys won't match `golden-circle` and the dispatcher/audit
  parse breaks. Use these four keys, always.
- **Scoring against the authoring skill's wishes instead of the brief.** A candidate is
  scored on whether it's a *good Golden Circle for this org* (per the brief), not on
  formatting compliance.
- **Halo from a great Why.** A compelling Why doesn't make the `evidence` score high —
  score sourcing independently.
- **Passing a low `customer_fit` because `clarity` is high.** The weighting protects
  against this, but don't fudge `customer_fit` upward to lift the weighted score.
- **Letting Stage 1 skip an alignment note** by treating "no upstream" as "no field."
  Record `upstream_aligned: true` with the reason (root stage).
- **Approver re-scoring instead of re-validating.** The Approver confirms the gate and
  runs the *root-constraint* check; it doesn't redo the Reviewer's per-criterion scoring
  (that's [[approval-protocol]]'s division of labor).

## Worked example

Stage 1, cycle 2, N=2 (matching the [[confidence-scoring]] worked example so the numbers
line up across skills).

- **Candidate 1** — `clarity 85`, `customer_fit 78`, `differentiation 90`, `evidence 80`.
  Weighted = `round(85·0.25 + 78·0.30 + 90·0.25 + 80·0.20) = 83`. `upstream_aligned: true`
  (root). 83 ≥ 80 → **ready**. Sub-score reasons: clarity 85 — inside-out sentence holds;
  customer_fit 78 — Why is customer-rooted but the brief tie is slightly indirect;
  differentiation 90 — the "transparent automation" How is genuinely distinctive; evidence
  80 — most claims cited, one `[ASSUMPTION]` flagged.
- **Candidate 2** — `clarity 70`, `customer_fit 60`, `differentiation 65`, `evidence 55`.
  Weighted = `round(70·0.25 + 60·0.30 + 65·0.25 + 55·0.20) = 63`. < 80 → **iterate**.
  Named deltas for the Creator: `customer_fit 60` — the How doesn't tie to a real
  customer pain; ground it in a brief-cited pain. `evidence 55` — three claims are
  unsourced; cite or flag `[ASSUMPTION]`.

Reviewer action via [[confidence-scoring]]: `approve_candidate_1`. The Approver then reads
candidate 1, confirms 83 ≥ 80, runs the root-constraint check (will this Why hold up as
the binding constraint for Stages 2–5?), and on a yes applies [[approval-protocol]] —
writing `APPROVED.md` and seeding the Stage 2 VPC task.
