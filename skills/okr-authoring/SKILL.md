---
name: okr-authoring
description: >-
  How the Stage 5 Creator (okr-creator) writes candidate OKR sets — the mechanical procedure for
  turning the research brief + the approved North Star into N diverse, well-formed candidate OKR
  sets, each Objective qualitative and time-bound, each Key Result an outcome with
  metric+baseline+target+timeframe and a trace to a North Star input node. Use whenever you are
  authoring or revising Stage 5 OKR candidates (candidate-{1..N}.md) and need the writing checklist
  and the exact candidate file shape. This is the authoring side of the okr-rubric standard — the
  checklist here is what the rubric scores. Trigger words: write OKRs, draft OKR candidates,
  author objectives and key results, OKR candidate file, phrase a key result, OKR set.
---

# OKR authoring (how the Creator writes the OKR set)

This is the **Creator's** procedure for Stage 5. It assumes the [[okr-method]] theory (what an Objective/KR is, outcome-not-output, ambition calibration, North-Star traceability) and produces the candidate artifacts the Reviewer will score. It is one of two sides of a single standard: **every item in the authoring checklist below is a criterion the [[okr-rubric]] scores.** Write to the checklist and you write to the rubric.

## When to use this

Use it when you are the `okr-creator` and have:
- the Stage 5 **research brief** (`artifacts/<run>/okr/research-brief.md`) — objective themes, candidate measurable results, baselines,
- the approved **North Star + input-metric tree** (`artifacts/<run>/north-star/APPROVED.md`), and every upstream `APPROVED.md`,
- an **N** for how many candidate sets to produce (default 3; 3–5 per the task file).

Pair it with [[candidate-generation]] (how to make the N sets genuinely *different*, not three phrasings of one set), [[metric-tree]] (every KR must target a tree node), and [[evidence-sourcing]] (baselines/targets are claims). You author; you never score or pick the winner — that's the Reviewer ([[okr-rubric]] + [[confidence-scoring]]) and Approver ([[approval-protocol]]).

## The authoring checklist (== the rubric criteria)

Each candidate OKR set must satisfy all four, because each is a scored rubric criterion:

1. **Measurability** — every KR has an explicit **metric, baseline, target, and timeframe**; each is gradeable 0–100% at period end with one number. *(→ rubric `measurability`.)*
2. **Outcome focus** — KRs state *outcomes* (a metric/customer/world change), not *outputs* (things shipped or done). Milestone KRs only as a justified exception. *(→ rubric `outcome_focus`.)*
3. **Ambition calibration** — targets are a real stretch from baseline with an evidence-backed path; neither sandbagged nor fantasy. *(→ rubric `ambition_calibration`.)*
4. **North-Star traceability** — every Objective advances the North Star and every KR moves a named node in its approved input-metric tree; the set as a whole would move the North Star this period. *(→ rubric `northstar_traceability`.)*

If you cannot satisfy one of these for an item (e.g. no baseline exists), **flag it explicitly in the candidate** rather than fudging — the Reviewer would rather see an honest "baseline unknown — flagged" than an invented number.

## Procedure (mechanical)

```
1. Read [[okr-method]] (theory), the research brief, the approved North Star + input-metric tree,
   and every upstream APPROVED.md. List the North Star tree's input nodes — these are your
   legal KR targets.
2. Derive 2–4 Objective themes from the brief. For each, write a qualitative, time-bound,
   inspirational Objective (a direction, not a metric). Confirm it ladders to the North Star.
3. For each Objective, draft 2–4 Key Results. For each KR, fill all five fields:
      metric · baseline (from brief; flag if unknown) · target · timeframe · trace (which tree node).
   Phrase every KR as an OUTCOME (metric moving), never an output (thing shipped).
4. Calibrate each target: a real stretch from baseline, with a one-line evidence-backed path
   (cite the brief). Reject sandbag (≈baseline) and fantasy (no path) targets.
5. Run the candidate through the authoring checklist (the 4 criteria above). Fix or flag misses.
6. Diverge: produce N *materially different* candidate sets per [[candidate-generation]] —
   vary the strategic bet (e.g. breadth/acquisition-led vs. depth/retention-led vs.
   efficiency-led), not just the wording. Each must still be valid and traceable.
7. Source every baseline/target per [[evidence-sourcing]]; unknowns → flagged open questions,
   not invented numbers.
8. Write each candidate to artifacts/<run>/okr/candidates/candidate-{i}.md in the shape below.
```

## Candidate file shape

Write each candidate as `artifacts/<run>/okr/candidates/candidate-{i}.md`:

```markdown
# OKR set — candidate {i}  ·  run <run>  ·  period <e.g. Q3-2026>
Strategic bet: <the one-line angle that makes this candidate distinct — e.g. "retention-led">

## Objective 1 — "<qualitative, inspirational, time-bound direction>"
Ladders to North Star via: <input-metric tree node(s)>

| KR | Metric | Baseline | Target | By | Traces to (tree node) | Evidence / flag |
|----|--------|----------|--------|----|-----------------------|-----------------|
| 1.1 | confirmation rate | 55% (tier-A analytics) | 75% | Q3 end | confirmation rate | 2 A/B tests, brief §3 |
| 1.2 | show rate | 82% | 90% | Q3 end | show rate | benchmark, brief §4 |

## Objective 2 — "<…>"
Ladders to North Star via: <…>
| KR | Metric | Baseline | Target | By | Traces to | Evidence / flag |
| … |

## Notes
- Open questions / flagged unknowns: <baselines you could not source>
- Why this set is distinct from the other candidates: <the strategic bet, restated>
```

Keep the table fields exact — `Baseline`, `Target`, `By`, and `Traces to` are what the Reviewer reads to score `measurability` and `northstar_traceability`. A KR row missing any of them is, by definition, not measurable.

## Non-negotiable rules

- **Every KR is an outcome with metric + baseline + target + timeframe.** No naked "improve X"; no output phrased as a KR. *(Source: [[okr-method]]; handover §6 Stage 5 "measurable" + "outcome-not-output".)*
- **Every KR traces to a node in the approved North Star input-metric tree; every Objective ladders to the North Star.** Off-tree KR → flag it, don't include it silently. *(Source: handover §5/§6; [[metric-tree]].)*
- **Objectives are qualitative + time-bound; numbers live in the KRs.** *(Source: [[okr-method]].)*
- **Targets are ambitious-not-impossible with a cited path.** No sandbag, no fantasy. *(Source: handover §6 Stage 5.)*
- **Produce N materially different candidates** (vary the strategic bet, not just wording). *(Source: [[candidate-generation]]; handover §4.1 Creator "produce N candidate artifacts".)*
- **Source baselines/targets or flag them; never invent a number.** *(Source: [[evidence-sourcing]].)*
- **Never score your own candidates or pick the winner.** *(Source: handover §4.1 — Creator "cannot score itself; pick the winner".)*

## Anti-patterns

- **Output KRs.** "Launch reminders v2." Rewrite as the outcome it's meant to produce ("confirmation rate 55% → 75%").
- **Phantom candidates.** Three candidate sets that differ only in wording. Vary the *bet* (acquisition vs. retention vs. efficiency) so the Reviewer has a real choice ([[candidate-generation]]).
- **Naked metrics.** A KR with a target but no baseline — ungradeable as a % attainment. Always pair baseline + target.
- **Invented baselines.** Writing "baseline 55%" when the brief never measured it. Flag "baseline unknown" instead — honesty scores higher than a fabricated number.
- **Objective-as-metric.** "Hit 75% confirmation." That's a KR. The Objective names the direction.
- **Off-tree KRs.** Targeting "total signups" when it's not a North Star input node. Either it's off-strategy (drop) or the tree is incomplete (flag for re-open) — never smuggle it in.
- **Sandbagging / fantasy targets.** 55% → 56% (pointless) or 55% → 99% with no path (un-actionable).

## Worked example (run `acme`)

Brief gives objective themes (kept appointments, clinic breadth) and baselines (confirmation 55% tier-A, show 82%, appts/clinic/wk 24). Approved North Star tree nodes: *active clinics, appts booked/clinic/wk, confirmation rate, show rate*.

**Candidate 1 — strategic bet: "retention-led" (maximize value per existing clinic):**

> **Objective 1 — "Make every booked appointment one the patient actually keeps."** Ladders to North Star via *confirmation rate*, *show rate*.
>
> | KR | Metric | Baseline | Target | By | Traces to | Evidence / flag |
> |----|--------|----------|--------|----|-----------|-----------------|
> | 1.1 | confirmation rate | 55% (tier-A) | 75% | Q3 end | confirmation rate | 2 A/B tests, brief §3 |
> | 1.2 | show rate | 82% (tier-A) | 90% | Q3 end | show rate | benchmark, brief §4 |
> | 1.3 | appts booked/clinic/wk | 24 (tier-A) | 30 | Q3 end | appts booked/clinic/wk | onboarding study, brief §5 |

**Candidate 2 — strategic bet: "breadth-led"** would instead lead with an Objective around *active clinics* (acquisition/activation) and KRs on that node. Same validity, different bet — that's the divergence the Reviewer needs.

Note the discipline: KR 1.1 is the *outcome* ("confirmation rate 55→75"), not the output ("launch reminders v2"); every KR has all five fields and a tree-node trace; targets stretch with cited evidence. This candidate is built to pass [[okr-rubric]] on all four criteria — which is the point: authoring and rubric are one standard.
