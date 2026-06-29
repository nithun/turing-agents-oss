---
name: vpc-rubric
description: >-
  The Stage 2 scoring rubric for the Value Proposition Canvas — the named, weighted criteria
  (profile_accuracy, canvas_completeness, fit_quality, differentiation, evidence) the vpc-reviewer
  scores each candidate on 0-100, plus the hard Golden-Circle upstream-alignment pass/fail gate the
  vpc-approver enforces. This rubric is the vpc-authoring checklist turned into scored criteria —
  the two are two sides of one standard. Use when you are the vpc-reviewer producing the confidence
  JSON for VPC candidates, or the vpc-approver running the final Stage 2 gate. Trigger words: VPC
  rubric, score a value proposition canvas, VPC criteria, evaluate the VPC, profile accuracy,
  canvas completeness, fit quality, VPC review, value proposition scoring.
---

# VPC rubric (the Stage 2 scoring standard)

This is the measuring instrument for Stage 2 — the criteria the `vpc-reviewer` scores each Value Proposition Canvas candidate against, fed into the shared [[confidence-scoring]] engine, and the alignment gate the `vpc-approver` enforces via [[approval-protocol]]. **It is the [[vpc-authoring]] checklist expressed as scored criteria**: every authoring checklist item [A]–[F] becomes a criterion here, so a candidate that satisfied the authoring standard scores high by construction, and a low score points straight back at the authoring item that was missed.

## When to use this

Use it when you are:
- the `vpc-reviewer`, scoring `artifacts/<run>/vpc/candidates/candidate-{1..N}.md` — load this for the criteria/weights/bands, then run the math and emit the JSON per [[confidence-scoring]]; or
- the `vpc-approver`, re-checking the recommended candidate's score and running the independent Golden-Circle alignment pass per [[approval-protocol]].

You need each candidate, the research brief (Customer Profile + ranked jobs/pains/gains), and the approved `artifacts/<run>/golden-circle/APPROVED.md`. Load [[product-strategy-foundations]] first.

## The criteria (the `criteria` keys in the review JSON)

Five weighted criteria, each scored **0-100**, plus a separate hard pass/fail alignment gate. The criterion keys below are the exact keys the Reviewer writes into the [[confidence-scoring]] JSON `criteria` object. **Weights sum to 1.0 (= 100 points).**

| Key | Weight | What it measures | Mirrors authoring item |
|---|---|---|---|
| `profile_accuracy` | 0.25 | Is the Customer Profile real, one-segment, customer-POV, and correctly ranked? | [A] |
| `canvas_completeness` | 0.15 | Are all three Value Map blocks filled, each reliever/creator citing a profile item? | [B] |
| `fit_quality` | 0.30 | Do relievers/creators address the TOP-ranked pains/gains; gaps stated; honest fit level? | [C] |
| `differentiation` | 0.15 | Is there a specific edge vs the current alternative, expressed through the GC How? | [D] |
| `evidence` | 0.15 | Are customer-outcome claims sourced or flagged [ASSUMPTION]? | [F] |
|  | **1.00** |  |  |

> `fit_quality` carries the most weight because fit is the entire point of the VPC (Osterwalder): a complete, accurate, well-sourced canvas whose two sides don't connect on what matters is a failed value proposition. Authoring item [E] (Golden-Circle alignment) is **not** a 0-100 criterion — it is the hard `upstream_aligned` pass/fail gate below, because a contradiction is disqualifying, not just point-docking (per [[confidence-scoring]]: a false alignment caps the verdict regardless of the weighted score).

### Score bands (per criterion, anchoring the shared scale)

Use the shared [[confidence-scoring]] band anchors, made concrete for Stage 2:

- **`profile_accuracy`** — 90-100: one segment, vivid customer-POV, all items ranked, matches the brief; 80-89: accurate, ranking slightly soft; 65-79: a real gap (blended segments OR unranked OR a feature-shaped "pain"); 40-64: profile is largely the Creator's projection, not the customer's; 0-39: no usable profile.
- **`canvas_completeness`** — 90-100: all three blocks full, every reliever/creator cites its ranked item; 80-89: complete, one or two citations loose; 65-79: a block thin or several elements unmapped; 40-64: a block missing or mostly unmapped features; 0-39: not a canvas.
- **`fit_quality`** — 90-100: all top-ranked pains/gains covered by the strongest relievers/creators, gaps declared, little waste, fit level honest; 80-89: top items covered, minor waste or one soft mapping; 65-79: relieves easy pains while a severe/frequent one is unaddressed, OR over-claims fit level; 40-64: weak or mostly absent mapping; 0-39: features with no fit.
- **`differentiation`** — 90-100: a specific, defensible edge on the top pain/gain that *is* the GC How; 80-89: clear edge, slightly generic; 65-79: differentiation asserted but generic ("better/faster"); 40-64: no real edge over the alternative; 0-39: undifferentiated.
- **`evidence`** — 90-100: every outcome claim sourced or cleanly flagged, riskiest assumption named; 80-89: well-sourced, a few soft spots; 65-79: several unflagged assumptions; 40-64: mostly unsupported; 0-39: asserted throughout.

## The hard upstream-alignment gate (`upstream_aligned`, pass/fail)

Independent of the five criteria, run the Golden-Circle alignment check (authoring item [E]). This is **binary** and **can cap the verdict** no matter how high the weighted score (per [[confidence-scoring]]):

- Products & Services express the approved Golden Circle **What**?
- The differentiation expresses the approved **How**?
- The whole value proposition serves the approved **Why**, for a segment the Why exists to serve?

All yes → `upstream_aligned: true`. Any contradiction → `upstream_aligned: false`, cite the contradicting Golden-Circle point. A `false` here can **never** yield a `ready` verdict — the candidate iterates (content fix) or escalates (genuine strategic conflict), regardless of a high weighted score. (Handover §3 principle 5; [[product-strategy-foundations]].)

## Procedure (mechanical)

```
1. Load this rubric (criteria, weights, bands) + the brief + the approved Golden Circle.
2. For each candidate, score the five criteria 0-100 using the bands; one concrete reason per sub-score.
   - For fit_quality, reconstruct the coverage table yourself (fit-mapping) — don't trust the Creator's claim.
3. weighted = round( profile_accuracy*0.25 + canvas_completeness*0.15 + fit_quality*0.30
                     + differentiation*0.15 + evidence*0.15 ).
4. Run the upstream-alignment gate → upstream_aligned true|false (cite GC point if false).
5. Verdict: weighted >= 80 AND upstream_aligned → "ready"; else fixable → "iterate"; unresolvable → needs_human.
6. Emit the confidence-scoring JSON (criteria keys = the five above) + prose deltas. Route per confidence-scoring.
   (Approver: re-check the recommended candidate against this rubric + run the independent alignment pass.)
```

## Non-negotiable rules

- **The criteria keys are exactly** `profile_accuracy`, `canvas_completeness`, `fit_quality`, `differentiation`, `evidence` — these are the `criteria` object keys in the review JSON; don't rename or add. *(Source: [[confidence-scoring]] schema; handover §4.2.)*
- **Weights sum to 1.0 (100 points)**: 0.25 / 0.15 / 0.30 / 0.15 / 0.15. Use these unless the task file overrides them; if you change them, they must still sum to 1.0 and you record it in `rationale`. *(Source: [[confidence-scoring]] "weights must sum to 1.0".)*
- **Golden-Circle alignment is the hard pass/fail gate, not a 0-100 criterion.** A contradiction caps the verdict regardless of the weighted score. *(Source: [[confidence-scoring]] upstream-alignment cap; handover §3 principle 5.)*
- **Reconstruct fit yourself** — the Reviewer recomputes the coverage table ([[fit-mapping]]); a Creator's "it fits" assertion is not a score. *(Source: handover §4.1 — the Reviewer is an independent critic.)*
- **This rubric mirrors [[vpc-authoring]] one-to-one.** If you find yourself scoring something the authoring checklist doesn't cover, the two have drifted — flag it for skill harvesting (B-019), don't improvise a criterion. *(Source: handover §7 pattern note — authoring + rubric are two sides of one standard.)*
- **Every sub-score needs a one-line reason and `iterate` feedback names the criterion + current score + the specific change.** *(Source: [[confidence-scoring]] non-negotiables.)*

## Anti-patterns

- **Halo from a vivid canvas.** A beautifully written Value Map can inflate `fit_quality` even when the relievers miss the severe pain. Score fit on the reconstructed coverage table, not on prose polish.
- **Treating Golden-Circle alignment as point-docking.** Knocking 10 points off for a GC contradiction instead of failing the hard gate — that lets a contradicting candidate sneak to `ready`. It's pass/fail.
- **Rewarding completeness over fit.** All three blocks full but nothing mapped to a top pain is a high `canvas_completeness` and a low `fit_quality` — the weighting (0.30 vs 0.15) is deliberate; respect it.
- **Accepting an over-claimed fit level.** "Product-market fit" at Stage 2 is a defect — cap `fit_quality` in the 65-79 band and name it.
- **Scoring against a rubric the Creator never had.** If you invent a criterion, the standard isn't shared — fix [[vpc-authoring]] and this skill together via harvesting.

## Worked example

Run `acme`, candidate 1 (the [[vpc-authoring]] / [[fit-mapping]] example). Upstream: Golden Circle approved.

- `profile_accuracy` **88** — one segment (solo clinics), customer-POV, ranked; ranking of the social job slightly soft.
- `canvas_completeness` **85** — all three blocks full; every reliever/creator cites a ranked item; one citation loose.
- `fit_quality` **86** — both top pains (no-shows, double-booking) and both top gains covered by the strongest relievers/creators; the social-job gap is *declared* out-of-scope; little waste; fit level honestly claimed as problem-solution only.
- `differentiation` **84** — "automation a solo owner runs alone" is a specific edge over paper+phone and *is* the GC "radically simple, mobile-first" How.
- `evidence` **80** — reminders backed by a pilot; the prediction creator cleanly flagged [ASSUMPTION] and named as the riskiest assumption.

`weighted = round(88·0.25 + 85·0.15 + 86·0.30 + 84·0.15 + 80·0.15) = round(22 + 12.75 + 25.8 + 12.6 + 12) = round(85.15) = 85`.

Upstream-alignment gate: products = the What ✓, differentiation = the How ✓, serves the Why for a Why-served segment ✓ → `upstream_aligned: true`.

Verdict: 85 ≥ 80 and aligned → **ready**. The Reviewer recommends `approve_candidate_1`; the `vpc-approver` re-checks via [[approval-protocol]] and writes `APPROVED.md`, seeding Stage 3. (Candidate 2, leading on the emotional job with thin evidence, scores `evidence 58` → `iterate` with the named delta.)
