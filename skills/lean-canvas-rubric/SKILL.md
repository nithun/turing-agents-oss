---
name: lean-canvas-rubric
description: >-
  The scoring rubric the lean-canvas-reviewer (and lean-canvas-approver) use to judge a
  Stage 3 Lean Canvas + MVP candidate. Defines the five weighted criteria the Reviewer
  scores 0-100 via the shared confidence-scoring skill — canvas_coherence, problem_solution_fit,
  mvp_focus, upstream_alignment, evidence_quality — with their weights (summing to 100),
  what each score band means per criterion, and the hard upstream-alignment gate. This
  rubric is the authoring self-check from lean-canvas-authoring turned into scored criteria:
  same standard, scored. Read it when you are the lean-canvas-reviewer scoring candidates or
  the lean-canvas-approver verifying the gate. Trigger words: lean canvas rubric, score canvas,
  canvas coherence, problem solution fit, MVP focus, upstream alignment, evidence quality,
  Stage 3 review criteria.
---

# Lean Canvas rubric (the Reviewer's scored standard)

## When to use this

Load this when you are the `lean-canvas-reviewer` scoring Stage 3 candidates, or the `lean-canvas-approver` verifying that the winning candidate cleared the gate. It supplies the **criteria, weights, and band anchors** that the shared [[confidence-scoring]] engine consumes — `confidence-scoring` does the math, the JSON schema, the gate logic, and the iteration cap; *this* skill names the Stage-3 criteria and tells you what each score means. It is the scoring counterpart of [[lean-canvas-authoring]]: the criteria below are exactly that skill's self-check items, so a canvas authored to the self-check should score well here. Use [[lean-canvas-method]] / [[mvp-scoping]] / [[problem-validation]] for the substance behind each criterion, and orient with [[product-strategy-foundations]].

Do not use this skill to author content (that is [[lean-canvas-authoring]]) or to pick the single winner (that is the Approver's [[approval-protocol]]). This is the measuring stick.

## The five criteria and weights

The Reviewer scores each candidate on these five criteria (0-100 each) and computes the weighted average. **Weights sum to 100** (shown as percentages for readability; [[confidence-scoring]] consumes them as the decimal `weight` shown in the last column, which sums to 1.0). These five criterion keys are the `criteria` object the Reviewer emits in the review JSON.

| Criterion key | Weight | Decimal | What it measures |
|---|---|---|---|
| `problem_solution_fit` | 30 | 0.30 | Are the problems real, evidenced, this-segment's, with existing alternatives — and does each solution bullet address its problem with the smallest feature? |
| `upstream_alignment` | 25 | 0.25 | Does the canvas honor the Golden Circle (Why/How/What) and the VPC (segment, value prop, pains/gains)? Does the UVP restate the VPC value prop? |
| `mvp_focus` | 20 | 0.20 | Does the MVP test the single riskiest assumption (not "phase 1"), with the smallest test and a falsifiable kill/continue threshold? |
| `canvas_coherence` | 15 | 0.15 | Are all 9 blocks filled/flagged, Problem↔Solution paired, Channels→Segment, plausible Revenue−Cost, non-vanity Key Metrics, honest Unfair Advantage? |
| `evidence_quality` | 10 | 0.10 | Is every factual input VERIFIED-with-citation or tagged [ASSUMPTION] + linked to an open question — no naked claims? |
| **Total** | **100** | **1.00** | |

`problem_solution_fit` carries the most weight because a Stage 3 canvas lives or dies on whether the problem is real and the solution fits it — everything else is downstream of that. `upstream_alignment` is second because a canvas that contradicts the Golden Circle or VPC fails the pipeline regardless of internal quality (and the hard alignment gate below can cap it).

## Band anchors per criterion

Use the shared band scale from [[confidence-scoring]] (90-100 exemplary · 80-89 strong/ready · 65-79 workable-with-a-gap · 40-64 significant-weakness · 0-39 fails). Here is what each band *means* for each criterion — score each in isolation (avoid halo scoring):

**`problem_solution_fit`**
- 90-100: top 1–3 problems are VERIFIED, segment-specific, each with a costed existing alternative; every solution bullet is the smallest thing that addresses its problem.
- 80-89: problems solid and paired; minor over-build in one solution bullet or one thinly-evidenced problem.
- 65-79: a real gap — one top problem is an assumption, or a solution bullet has no matching problem, or existing alternatives are vague.
- 40-64: problems are generic/"everyone", or solution is feature-led not problem-led.
- 0-39: no evidenced problem; solution in search of a problem.

**`upstream_alignment`**
- 90-100: UVP restates the VPC value prop verbatim-in-spirit; every block visibly respects the GC Why/How/What and the VPC segment; binding-constraints header present and accurate.
- 80-89: aligned, with one minor drift (e.g. a channel slightly off the How) that is noted.
- 65-79: a real tension with one upstream point that the candidate did not resolve.
- 40-64: a block silently contradicts an upstream artifact.
- 0-39: the canvas pursues a different segment/value prop than the approved VPC. (Triggers the hard gate below.)

**`mvp_focus`**
- 90-100: MVP targets the single riskiest assumption (risk-ranking shown), is the cheapest test that could falsify it, and states a pre-committed kill/continue threshold + cut scope.
- 80-89: right assumption and a threshold; the test could be slightly cheaper.
- 65-79: tests a real but not the riskiest assumption, or the threshold is soft.
- 40-64: MVP = a feature subset / "phase 1," not an experiment.
- 0-39: no falsifiable threshold; MVP cannot teach anything.

**`canvas_coherence`**
- 90-100: all 9 blocks filled/flagged; Problem↔Solution one-to-one; Channels reach the Segment; Revenue−Cost plausible; Key Metrics measure the real loop; Unfair Advantage is an honest moat or honest "none yet."
- 80-89: coherent with one soft spot (e.g. a vanity-ish metric) that is minor.
- 65-79: a blank block presented as if filled, or a faked Unfair Advantage (feature dressed as moat).
- 40-64: multiple incoherences (orphan solution, channel can't reach segment).
- 0-39: the nine blocks do not form one argument.

**`evidence_quality`**
- 90-100: every factual input tagged; VERIFIED claims cite a locatable source; assumptions all routed to open questions with the decision they block.
- 80-89: well-sourced with one or two un-cited minor claims.
- 65-79: several naked claims that should be tagged.
- 40-64: key inputs (e.g. willingness-to-pay) asserted as fact without source.
- 0-39: pervasive unsourced assertion; cannot tell fact from hope.

## The hard upstream-alignment gate

Beyond the weighted `upstream_alignment` *score*, run the **binary** `upstream_aligned` check from [[confidence-scoring]]: does the candidate **contradict** any approved upstream artifact (Golden Circle or VPC)? A contradiction sets `upstream_aligned: false`, which **caps the verdict at `iterate`/`escalate_human` no matter how high the weighted score** — a beautiful canvas that pursues the wrong segment or violates the GC How cannot be `ready`. (Handover §3 principle 5; [[product-strategy-foundations]].) This is independent of the `upstream_alignment` sub-score: a candidate can score 85 on the criterion and still be capped if it contains one flat contradiction.

## Procedure (mechanical)

Defer the scoring mechanics, JSON schema, action selection, and iteration cap to [[confidence-scoring]]. This skill's contribution to that procedure:

```
1. Load these five criteria + weights (sum to 1.0) into the confidence-scoring engine.
2. For each candidate, score each criterion 0-100 using the per-criterion band anchors above;
   write one concrete reason per sub-score.
3. Compute weighted = round(Σ criterion_score × weight).
4. Run the hard upstream_aligned check (binary) against the Golden Circle + VPC APPROVED.md.
5. Emit the review JSON with criteria keys exactly:
   {problem_solution_fit, upstream_alignment, mvp_focus, canvas_coherence, evidence_quality}.
6. Resolve action (approve_candidate_X / iterate / escalate_human) per confidence-scoring's gate logic.
7. For iterate, give the Creator per-criterion deltas (criterion + current score + the specific change).
```

## Non-negotiable rules

- **Score exactly these five criteria with these weights (sum to 1.0); the JSON `criteria` keys are `problem_solution_fit`, `upstream_alignment`, `mvp_focus`, `canvas_coherence`, `evidence_quality`.** *(Source: this rubric; the keys feed [[confidence-scoring]]'s schema.)*
- **A contradiction of any upstream artifact caps the verdict regardless of weighted score** (`upstream_aligned: false`). *(Source: [[confidence-scoring]]; handover §3 principle 5.)*
- **Score each criterion in isolation, with a one-line reason** — no halo scoring, no unexplained numbers. *(Source: [[confidence-scoring]] non-negotiables.)*
- **This rubric and [[lean-canvas-authoring]] are one standard.** If you would score a criterion low, the matching authoring self-check item is what failed — name it so the Creator can fix exactly that. *(Source: handover §7 pattern note — "the rubric is literally the authoring checklist scored".)*
- **Do not author or repair the canvas, and do not pick the single winner.** Score and route only. *(Source: [[confidence-scoring]]; handover §4.1.)*
- **`mvp_focus` requires a falsifiable threshold.** An MVP with no kill/continue rule cannot score above the 65-79 band on that criterion. *(Source: [[mvp-scoping]].)*

## Anti-patterns

- **Re-weighting on the fly.** Do not invent new weights per candidate; the weights are fixed so scores are comparable across candidates and cycles.
- **Letting a strong UVP carry a weak Problem block.** Halo scoring inflates `problem_solution_fit` off the back of a good `canvas_coherence`. Score each alone.
- **Passing a canvas that contradicts the VPC because the prose is great.** The hard gate exists for exactly this — cap it.
- **Soft iterate feedback.** "Improve the MVP" tells the Creator nothing. "`mvp_focus` 62: the MVP builds the full app instead of testing the switch-from-phone-reminders assumption; scope a concierge test with a kill threshold."
- **Scoring `evidence_quality` high because the canvas reads confidently.** Confident prose is not a citation; check for tags.
- **Skipping the binary alignment check when sub-scores are high.** It is independent and mandatory every cycle.

## Worked example — scoring Acme candidate 1, cycle 1

Upstream: Golden Circle + VPC both approved. Candidate 1 (the concierge-MVP canvas from [[lean-canvas-authoring]]/[[mvp-scoping]]).

- `problem_solution_fit` = **88** — three VERIFIED, segment-specific problems each with a costed existing alternative; solution bullets pair one-to-one; one bullet (10-min onboarding) is slightly more than "smallest." Strong band.
- `upstream_alignment` = **90** — UVP restates the VPC value prop; mobile-first channels honor the GC How; binding header present and accurate.
- `mvp_focus` = **85** — concierge MVP targets the riskiest (switch-and-pay) assumption with a pre-committed threshold (≥30% no-show reduction, ≥3/5 willing to pay). Could name the cut scope more sharply.
- `canvas_coherence` = **80** — all 9 blocks present; Unfair Advantage honestly "none yet" (not faked); Key Metrics are non-vanity. The honest empty-moat keeps it at the bottom of the strong band.
- `evidence_quality` = **78** — no-show pain VERIFIED [S5][S6]; the $49 price correctly tagged [ASSUMPTION] → open question. One un-cited claim about competitor pricing keeps it just below 80.

`weighted = round(88·0.30 + 90·0.25 + 85·0.20 + 80·0.15 + 78·0.10) = round(26.4 + 22.5 + 17 + 12 + 7.8) = round(85.7) = 86`. Binary `upstream_aligned: true` (no contradiction). 86 ≥ 80 and aligned → **verdict `ready`**. The Reviewer emits the JSON with these five keys and recommends `approve_candidate_1` to the Approver ([[approval-protocol]]); the one sub-80 criterion (`evidence_quality` 78) is noted as a minor cite-the-competitor-pricing fix, not a blocker.
