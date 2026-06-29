---
name: north-star-rubric
description: >-
  The scoring rubric for Stage 4 (North Star) of the product-strategy pipeline — the criteria,
  weights, and 0-100 score bands the north-star-reviewer uses (via the shared confidence-scoring
  skill) to judge each North Star candidate, and the upstream-alignment gate the north-star-approver
  enforces. The six criteria are value_capture, leading_quality, tree_quality, gameability,
  alignment, and measurability (weights sum to 100). This rubric IS the north-star-authoring
  checklist turned into scored criteria, so a candidate authored to that checklist maps one-for-one
  to these scores. Use whenever you are the north-star-reviewer scoring candidates or the
  north-star-approver gating at >=80%. Trigger words: North Star rubric, score a North Star,
  North Star criteria, value capture score, gameability score, North Star confidence, Stage 4
  scoring, North Star approval gate.
---

# North Star rubric (the Stage 4 scoring standard)

## When to use this

Read this when you are the **`north-star-reviewer`** scoring Stage 4 candidates, or the **`north-star-approver`** gating the winner. It defines the criteria, their weights, and the 0–100 band meaning for each. This rubric is the *scoring* half of the Stage 4 standard, and it is deliberately **the [[north-star-authoring]] checklist turned into scored criteria** — each authoring section maps to exactly one criterion here, so a candidate written to that standard can be scored mechanically.

This rubric supplies the **per-criterion keys** that the shared [[confidence-scoring]] engine consumes: you (the Reviewer) score each criterion 0–100, [[confidence-scoring]] computes the weighted average and applies the hard upstream-alignment pass/fail, and the result drives `approve / iterate / escalate_human` with the **gate = 80** and the **3-cycle iteration cap**. The Approver then re-checks alignment via [[approval-protocol]]. Read [[north-star-method]] for the underlying theory the criteria operationalize.

## The criteria (weights sum to 100)

These six criteria are the `criteria` keys you put in the [[confidence-scoring]] review JSON for each candidate. Weights are expressed as percentages summing to **100**; the [[confidence-scoring]] engine normalizes them to 1.0 for the weighted average (so e.g. a 25-weight criterion contributes `score × 0.25`).

| # | Criterion (JSON key) | Weight | Maps to authoring §            | What it measures |
|---|----------------------|:------:|--------------------------------|------------------|
| 1 | `value_capture`      | **30** | §1 metric + §2 value rationale | Does a one-unit rise mean a customer got the **core value** the product exists to deliver — not motion, not business outcome? The value-capture test (handover §6 "capture delivered customer value"). |
| 2 | `gameability`        | **20** | §5 gameability analysis        | How **hard is it to inflate the metric without delivering value**? Higher score = harder to game / well-guarded (handover §6 "gameability"). |
| 3 | `leading_quality`    | **15** | §3 leading-vs-lagging          | Is the metric **leading** (actionable now, precedes the lagging outcome it predicts) rather than a lagging result (handover §6 "leading-vs-lagging quality")? |
| 4 | `tree_quality`       | **15** | §4 input-metric tree           | Is there a real **input tree** of 3–5 leading drivers with a stated roll-up relationship, each causal/independent/value-tied (handover §5; [[metric-tree]])? |
| 5 | `alignment`          | **10** | §2 ties to Why/VPC/MVP         | Does the metric cohere with the approved **Golden Circle / VPC / Lean Canvas+MVP** (handover §3 principle 5)? *Also enforced as the hard pass/fail gate below.* |
| 6 | `measurability`      | **10** | §6 measurement definition      | Is the metric **operationally defined and instrumentable** (numerator/denominator/population/window), or is the instrumentation gap honestly flagged? |
| | **Total**            | **100**| | |

> Why these weights: `value_capture` dominates because a North Star that doesn't capture the right value is wrong no matter how clean the rest is. `gameability` is weighted heavily (20) because a gameable North Star actively misdirects the whole org — it is worse than no North Star. `leading_quality` and `tree_quality` make the metric *operable*. `alignment` and `measurability` are necessary hygiene but rarely the deciding axis (and `alignment` additionally gates hard, below, so its in-rubric weight is intentionally modest).

## Score bands (apply per criterion, 0–100)

Use the shared [[confidence-scoring]] band anchors, specialized here so two reviewers would land within a few points:

- **90–100 — exemplary.** Nothing material to improve on this criterion.
  - *value_capture:* a one-unit rise unambiguously means the customer got the org's core value; airtight path to business success.
  - *gameability:* no cheap value-free way to move it; a value-completion metric with guardrails.
  - *leading_quality:* clearly leading; names the lagging outcome it precedes and the mechanism.
  - *tree_quality:* 3–5 leading inputs, explicit roll-up math, each input causal/independent/value-tied and sourced.
  - *alignment:* visibly serves the Why, reflects VPC gains, and is movable by the MVP — quoted/cited.
  - *measurability:* precise numerator/denominator/population/window; instrumentable today.
- **80–89 — strong (the "ready" band).** Minor polish only; the criterion is essentially right.
- **65–79 — workable, real gap.** Iterate-worthy. *(e.g. value_capture: captures *a* value but not crisply *our* value; gameability: one plausible gaming path under-guarded; tree: only 2 inputs or roll-up math implicit.)*
- **40–64 — significant weakness.** Needs rework, not polish. *(e.g. metric is half-vanity; tree is a list with no relationship; gaming is easy.)*
- **0–39 — fails the criterion.** *(e.g. value_capture: it's a revenue/vanity metric; gameability: trivially pumped without value; tree: absent.)*

## The hard upstream-alignment gate (pass/fail, can cap)

Independent of the weighted score, run the binary `upstream_aligned` check from [[confidence-scoring]]: read every upstream `APPROVED.md` (Golden Circle, VPC, Lean Canvas+MVP) and verify the North Star **does not contradict any of them**. A North Star that captures value the Golden Circle never claimed, or that the MVP cannot plausibly move, is `upstream_aligned: false` — and **a `false` here caps the verdict at `iterate`/`escalate_human` no matter how high `weighted` is** (handover §3 principle 5). This is separate from, and stricter than, the in-rubric `alignment` criterion: the criterion scores *degree* of fit; the gate kills *contradiction*.

## Procedure (Reviewer)

```
1. Load [[north-star-method]] (theory) + this rubric + every upstream APPROVED.md.
2. For each candidate-{i}.md:
   a. Score the six criteria 0-100 using the bands above; one concrete reason per sub-score.
   b. Hand the six scores + weights to [[confidence-scoring]] → weighted average.
   c. Run the hard upstream-alignment check → upstream_aligned true|false (cite the contradicting point if false).
   d. Verdict: weighted >= 80 AND upstream_aligned → "ready"; else fixable → "iterate"; un-judgeable → needs_human.
3. Action across candidates: a ready candidate → approve_candidate_X (highest ready); else iterate (under cap); else escalate_human.
4. Write artifacts/<run>/north-star/review-{cycle}.md: the [[confidence-scoring]] JSON block (criteria keys =
   value_capture, gameability, leading_quality, tree_quality, alignment, measurability) + prose deltas.
5. needs_human → emit [[human-questionnaire]], move task Blocked/@you. ready → hand to [[approval-protocol]].
```

The Reviewer never picks the single winner and never authors content — it scores and routes (see [[confidence-scoring]] non-negotiables).

## Procedure (Approver)

Per [[approval-protocol]]: confirm the winning candidate's `weighted >= 80` and `upstream_aligned: true`, then run an **independent** alignment pass against every upstream `APPROVED.md` (does this North Star *actually* serve the approved Why, reflect the VPC, and is it movable by the MVP?). Re-examine `gameability` first-hand — a gameable North Star that slipped through is the costliest miss. If both pass, write `north-star/APPROVED.md` (the metric + its input tree + the approval record) and seed the Stage 5 (OKR) Backlog task. If either fails, send back with a written reason (scoring miss → Reviewer; content miss → Creator; strategic conflict → human).

## Non-negotiable rules

- **Use exactly these six criteria keys** in the [[confidence-scoring]] JSON — `value_capture`, `gameability`, `leading_quality`, `tree_quality`, `alignment`, `measurability` — with the weights above (sum 100, normalized to 1.0). *(Source: handover §4.2 schema; §6 Stage 4 rubric criteria.)*
- **`value_capture` is the heaviest criterion (30).** A North Star that captures the wrong value fails the stage regardless of polish. *(Source: handover §6 Stage 4 row — "capture delivered customer value".)*
- **Score `gameability` ruthlessly (weight 20).** A gameable North Star misdirects the whole org; it is worse than none. *(Source: handover §6 Stage 4 rubric — "gameability".)*
- **The hard upstream-alignment check caps the verdict** — `upstream_aligned: false` can never be `ready`, independent of `weighted`. *(Source: handover §3 principle 5; [[confidence-scoring]].)*
- **Gate = 80, iteration cap = 3** unless the task file overrides; at the cap, escalate. *(Source: handover §4.2; [[confidence-scoring]].)*
- **Every sub-score carries a one-line reason; the JSON block is mandatory and must match the schema.** *(Source: [[confidence-scoring]] non-negotiables.)*
- **This rubric mirrors [[north-star-authoring]] one-for-one** — keep them consistent; if one changes, change the other (handover §7 pattern note: "the rubric is literally the authoring checklist scored").

## Anti-patterns

- **Rewarding a polished revenue metric.** A beautifully measured, perfectly aligned ARR metric still fails `value_capture` (it's a lagging business outcome). High other-criteria scores must not rescue a `value_capture` floor.
- **Under-scoring gameability because the metric "feels fine".** Always run the cynical-team test from §5 yourself; if you can pump it for free, gameability is low no matter how nice the metric reads.
- **Halo from a great input tree.** A brilliant `tree_quality` doesn't lift `value_capture` — score each criterion in isolation (see [[confidence-scoring]] anti-patterns).
- **Skipping the hard alignment gate** because the in-rubric `alignment` criterion scored high. The criterion (degree) and the gate (contradiction) are different checks; run both every cycle.
- **Gaming the gate** — nudging a 78 to 80 to stop iterating. Score honestly; the gate exists to catch exactly that.
- **Escalating to a human on the first weak cycle.** Iterate with named deltas first; escalate only at the cap or on genuine un-resolvable ambiguity ([[human-questionnaire]]).

## Worked example (run `acme`)

Scoring the three candidates authored in [[north-star-authoring]]'s example, cycle 1. Upstream: Golden Circle, VPC, Lean Canvas+MVP all approved (so the hard alignment check is live).

- **Candidate 1 — "appointments KEPT / clinic / week".** value_capture 92 (a kept appointment *is* the Why), gameability 88 (a kept appointment can't be faked cheaply), leading_quality 78 (leading vs revenue, but show rate lags within-funnel), tree_quality 85 (4 leading inputs, funnel roll-up stated), alignment 90, measurability 80.
  `weighted = round(92·.30 + 88·.20 + 78·.15 + 85·.15 + 90·.10 + 80·.10) = round(27.6 + 17.6 + 11.7 + 12.75 + 9 + 8) = round(86.65) = 87`. upstream_aligned: true → **ready**.
- **Candidate 2 — "confirmations completed / clinic / week".** value_capture 74 (confirmation ≠ value delivered), gameability 55 (auto-confirm gaming under-guarded), leading_quality 88, tree_quality 80, alignment 78, measurability 82.
  `weighted = round(74·.30 + 55·.20 + 88·.15 + 80·.15 + 78·.10 + 82·.10) = round(22.2 + 11 + 13.2 + 12 + 7.8 + 8.2) = round(74.4) = 74`. <80 → **iterate**: deltas "gameability 55 — add a guardrail distinguishing real vs auto-confirmation, or move the metric to 'kept'; value_capture 74 — a confirmation isn't the value, a *kept* appointment is."
- **Candidate 3 — "active clinics running a confirmed schedule / week".** value_capture 70 (breadth only — depth of value invisible), gameability 72, leading_quality 82, tree_quality 78, alignment 80, measurability 85.
  `weighted = round(70·.30 + 72·.20 + 82·.15 + 78·.15 + 80·.10 + 85·.10) = round(21 + 14.4 + 12.3 + 11.7 + 8 + 8.5) = round(75.9) = 76`. <80 → **iterate**.

Action: `approve_candidate_1` (weighted 87, aligned). The review JSON carries all three with these criteria keys; the Approver re-runs the alignment + gameability check on candidate 1 via [[approval-protocol]], writes `north-star/APPROVED.md`, and seeds the Stage 5 OKR task.
