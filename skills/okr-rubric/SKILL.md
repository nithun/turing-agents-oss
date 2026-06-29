---
name: okr-rubric
description: >-
  The Stage 5 scoring rubric for OKR sets — the four named criteria (measurability, outcome_focus,
  ambition_calibration, northstar_traceability), their weights (sum to 100), the 0-100 band meaning
  per criterion, and the hard North-Star-traceability upstream-alignment check. Use whenever you are
  the okr-reviewer scoring candidate OKR sets, or the okr-approver confirming the >=80 gate and
  alignment before approving. This rubric is the okr-authoring checklist turned into scored criteria;
  its criterion names are the exact keys the Reviewer emits in the confidence-scoring JSON. Trigger
  words: score OKRs, OKR rubric, grade OKR candidates, OKR review criteria, OKR confidence score,
  approve OKR set, North Star traceability check.
---

# OKR rubric (how the Reviewer/Approver score the OKR set)

This is the **scoring** side of the Stage 5 standard. It is [[okr-authoring]]'s checklist turned into measurable criteria: the four things the Creator was told to satisfy are the four things scored here. The Reviewer (`okr-reviewer`) loads this rubric, scores each candidate with [[confidence-scoring]], and emits the canonical review JSON; the Approver (`okr-approver`) uses the same criteria + the hard alignment check at the ≥80 gate ([[approval-protocol]]).

## When to use this

Use it when you are:
- the **`okr-reviewer`** — to get the criteria, weights, and band anchors that drive [[confidence-scoring]]; the criterion names below are the exact keys you put in the `criteria` object of the review JSON.
- the **`okr-approver`** — to re-confirm `weighted ≥ 80`, run your own North-Star-traceability alignment pass, and select one winner ([[approval-protocol]]).

Read [[okr-method]] (why each rule exists) and [[okr-authoring]] (what the Creator was scored against) alongside it. The mechanical scoring math, band scale, JSON schema, gate (80), and iteration cap (3) all live in [[confidence-scoring]] — this skill supplies only the *stage-specific* criteria, weights, and what each score band means.

## The criteria (weights sum to 100)

These four criteria are the `criteria` keys in the [[confidence-scoring]] JSON. Score each 0–100 independently, then compute the weighted average. Weights are given as integers summing to **100**; convert to the 0–1.0 fractions [[confidence-scoring]] uses by dividing by 100 (e.g. `35 → 0.35`). Weights sum to 100 so the math stays inspectable.

| Criterion (JSON key) | Weight | What it scores |
|---|---|---|
| `measurability` | 30 | Does every KR have metric + baseline + target + timeframe, gradeable 0–100% with one number? |
| `outcome_focus` | 25 | Are KRs outcomes (a metric/world change), not outputs (things shipped/done)? |
| `northstar_traceability` | 30 | Does every Objective ladder to the North Star and every KR trace to a node in its approved input-metric tree? |
| `ambition_calibration` | 15 | Are targets a real, evidence-backed stretch — neither sandbagged nor fantasy? |

`measurability` and `northstar_traceability` carry the most weight: an OKR set that can't be graded, or that doesn't move the North Star, has failed at its core job even if it reads well. `ambition_calibration` is lightest — a sound but conservatively-calibrated set is still usable, while an unmeasurable or off-strategy one is not.

Each criterion maps to exactly one [[okr-authoring]] checklist item; that is the authoring↔rubric symmetry. If you find yourself wanting to score something not covered by these four keys, it belongs in [[okr-method]] as a rule first (and likely in the alignment check), not as an ad-hoc deduction.

## Band meaning per criterion

Use the global band scale from [[confidence-scoring]] (90-100 exemplary, 80-89 ready, 65-79 workable-with-a-gap, 40-64 significant-weakness, 0-39 fails). What each band *means for this stage*:

**`measurability` (30)** — every KR a gradeable number.
- **90-100** — every KR has metric, baseline, target, timeframe; all numbers sourced; the set could be graded today.
- **80-89** — all KRs measurable; one or two baselines flagged-unknown but honestly marked.
- **65-79** — one KR missing a baseline or timeframe; gradeable but with a real gap.
- **40-64** — multiple KRs lack a baseline/target; attainment can't be computed for several.
- **0-39** — KRs are qualitative wishes ("improve X") with no metric.

**`outcome_focus` (25)** — outcomes, not outputs.
- **90-100** — all KRs are metric/world-change outcomes; any milestone KR is a justified exception.
- **80-89** — outcomes throughout; at most one borderline KR that leans activity-ish.
- **65-79** — one or two KRs are outputs ("launch X") that should be reworded to their outcome.
- **40-64** — half the set is outputs/tasks; it's a delivery plan, not an outcome set.
- **0-39** — KRs are a to-do list; nothing measures a result.

**`northstar_traceability` (30)** — ladders to the North Star and its tree.
- **90-100** — every Objective advances the North Star; every KR names a node in the approved input-metric tree; the set as a whole would move the North Star this period.
- **80-89** — full traceability with at most one KR whose tree-node trace is implicit rather than stated.
- **65-79** — one KR targets a metric not clearly in the tree (off-tree) — flagged but unresolved.
- **40-64** — several KRs are off-tree, or an Objective doesn't plausibly advance the North Star.
- **0-39** — the set targets metrics the North Star doesn't care about; off-strategy.

**`ambition_calibration` (15)** — stretch, not sandbag or fantasy.
- **90-100** — every target a real stretch from baseline with a cited, plausible path.
- **80-89** — targets stretch appropriately; one is a touch conservative or a touch aggressive but defensible.
- **65-79** — a sandbagged target (≈baseline) or an over-reach with thin evidence.
- **40-64** — multiple targets are sandbagged or fantasy; the set won't drive real change or is demoralizing.
- **0-39** — targets are arbitrary, unsourced, or disconnected from baselines.

## The hard alignment check (North-Star traceability)

Beyond the weighted criteria, [[confidence-scoring]] requires a binary `upstream_aligned` pass/fail against **every** upstream `APPROVED.md`. For Stage 5 the **defining** alignment is the North Star (Stage 5 is the bottom of the pipeline), but you still check *all* upstream artifacts:

- **North Star (Stage 4) — the primary gate.** Every Objective advances the North Star; every KR moves a node in its approved input-metric tree. A set targeting off-tree metrics → `upstream_aligned: false`, which **caps the verdict at iterate/escalate no matter how high `weighted` is** ([[confidence-scoring]]).
- **Lean Canvas / MVP, VPC, Golden Circle.** Sanity-check the OKR set doesn't contradict them (e.g. KRs pushing a segment the VPC de-prioritized, or revenue the Lean Canvas's model doesn't support).

`northstar_traceability` appears *both* as a weighted criterion (degree of traceability) *and* in the binary alignment check (any hard contradiction caps the verdict). They are not redundant: the criterion grades *how well* it traces; the check vetoes *any* genuine contradiction. (Handover §3 principle 5, §4.2.)

## Procedure (defer the math to confidence-scoring)

```
1. Load [[confidence-scoring]] (band scale, JSON schema, gate=80, cap=3) and this rubric
   (criteria, weights, band meanings).
2. Read the brief, the candidates, and every upstream APPROVED.md — especially the North Star
   + its input-metric tree (the legal KR targets).
3. For each candidate, score the 4 criteria 0-100 using the band meanings above; one concrete
   reason per sub-score. weighted = round(Σ score × weight/100).
4. Run the hard North-Star-traceability alignment check → upstream_aligned true|false (cite the
   off-tree KR or contradicted artifact if false).
5. Emit the review JSON per [[confidence-scoring]] with criteria keys EXACTLY:
   measurability, outcome_focus, northstar_traceability, ambition_calibration.
6. action: approve_candidate_X (>=80 & aligned) | iterate (<80, fixable) | escalate_human
   (cap reached or needs_human). iterate feedback names the criterion, score, and the fix.
7. ready → Approver ([[approval-protocol]]); iterate → Creator with deltas; escalate → human
   ([[human-questionnaire]]).
```

## Non-negotiable rules

- **Use exactly these four criterion keys** — `measurability`, `outcome_focus`, `northstar_traceability`, `ambition_calibration` — in the [[confidence-scoring]] JSON. They mirror the [[okr-authoring]] checklist 1:1. *(Source: handover §7 pattern note — "the rubric is literally the authoring checklist scored".)*
- **Weights sum to 100** (= 1.0 after /100 for the confidence-scoring math): 30/25/30/15. *(Source: this skill; [[confidence-scoring]] requires weights sum to 1.0.)*
- **A KR with no baseline/target/timeframe caps `measurability`** — it cannot be graded, so it is not a Key Result. *(Source: [[okr-method]]; handover §6 Stage 5 "measurable".)*
- **An off-tree KR or an Objective that doesn't advance the North Star fails the alignment check** (`upstream_aligned: false`) and caps the verdict regardless of `weighted`. *(Source: handover §3 principle 5; [[confidence-scoring]].)*
- **Defer all scoring math, the gate (80), and the cap (3) to [[confidence-scoring]];** this skill only supplies stage criteria + bands. *(Source: handover §4.2; [[confidence-scoring]].)*
- **The Reviewer scores and recommends; the Approver selects.** Don't pick the single winner in the review. *(Source: handover §4.1/§4.4.)*
- **Every sub-score gets a one-line reason** — an unexplained number isn't a review. *(Source: [[confidence-scoring]].)*

## Anti-patterns

- **Inventing extra criteria.** Adding a `feasibility` or `clarity` key the Creator wasn't authoring to breaks the authoring↔rubric symmetry. Score only the four; raise new rules into [[okr-method]] first.
- **Letting a polished read inflate `northstar_traceability`.** A beautifully-written set targeting off-tree metrics scores *low* here and fails the alignment check — eloquence is not alignment.
- **Halo from `measurability`.** A perfectly measurable set of *output* KRs is still a low `outcome_focus`. Score each criterion in isolation.
- **Waving through an off-tree KR** because the rest is strong. The alignment check is independent and mandatory; a real contradiction caps the verdict.
- **Vague iterate feedback.** "Make the KRs better." Say: "`outcome_focus` 60: KR 2.1 'launch billing' is an output — reword to the outcome it should produce, e.g. 'paid-conversion 4% → 7%'."
- **Renaming the JSON keys.** Emitting `measurable` instead of `measurability`, or `traceability` instead of `northstar_traceability`, breaks the dispatcher/audit parse. Use the keys verbatim.

## Worked example (run `acme`, cycle 1, N=2)

Upstream North Star: "Confirmed appointments kept per clinic per week"; tree nodes: *active clinics, appts booked/clinic/wk, confirmation rate, show rate*. Criteria + weights: `measurability 30`, `outcome_focus 25`, `northstar_traceability 30`, `ambition_calibration 15` (sum 100).

- **Candidate 1** (retention-led; from the [[okr-authoring]] example) — all three KRs have metric+baseline+target+timeframe and trace to tree nodes; all are outcomes; targets stretch with cited evidence.
  - `measurability` 90, `outcome_focus` 88, `northstar_traceability` 92, `ambition_calibration` 85.
  - `weighted = round(90·0.30 + 88·0.25 + 92·0.30 + 85·0.15) = round(27 + 22 + 27.6 + 12.75) = round(89.35) = 89`. `upstream_aligned: true` (every KR on a tree node). → **ready**.
- **Candidate 2** — strong Objectives but KR 2.1 is "launch self-serve booking" (an output) and KR 2.3 targets "total signups" (off-tree).
  - `measurability` 75, `outcome_focus` 55 (one output KR), `northstar_traceability` 60 (one off-tree KR), `ambition_calibration` 70.
  - `weighted = round(75·0.30 + 55·0.25 + 60·0.30 + 70·0.15) = round(22.5 + 13.75 + 18 + 10.5) = round(64.75) = 65`. The off-tree KR 2.3 also sets `upstream_aligned: false` → caps at **iterate** regardless. Deltas: "`outcome_focus` 55: KR 2.1 is an output — reword to its outcome ('paid bookings 4% → 7%'); `northstar_traceability` 60 + alignment false: KR 2.3 'total signups' is off-tree — retarget the *active clinics* node or flag a tree gap."

Action: `approve_candidate_1`; the JSON carries criteria keys `measurability`/`outcome_focus`/`northstar_traceability`/`ambition_calibration` exactly, then prose with the sub-score reasons and Candidate 2's deltas. Candidate 1 goes to [[approval-protocol]] for the Approver's own North-Star-traceability pass and final selection.
