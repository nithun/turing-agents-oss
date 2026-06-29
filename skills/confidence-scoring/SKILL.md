---
name: confidence-scoring
description: How a stage Reviewer in the product-strategy quad scores each candidate artifact 0-100 against a weighted rubric, runs the hard upstream-alignment pass/fail check, emits the canonical review JSON, and decides approve / iterate / escalate-to-human. Use whenever you are a *-reviewer agent (golden-circle-reviewer, vpc-reviewer, lean-canvas-reviewer, north-star-reviewer, okr-reviewer) judging candidates and must produce a defensible numeric confidence with the >=80 gate and the 3-cycle iteration cap. Not for picking the single winner (that is the Approver's job — see approval-protocol) or for authoring content (that is the Creator's job).
---

# Confidence scoring (the Reviewer's measuring instrument)

This is the shared scoring engine used by all five stage **Reviewers** in the product-strategy squad. It turns a subjective "is this candidate good enough?" judgment into a reproducible number, a pass/fail alignment gate, and one of three machine-readable actions. The Reviewer is an *independent critic*: it never wrote the candidates it scores, and it never picks the final winner — it measures, then routes.

## When to use this

Use it when you are a `*-reviewer` agent and have:
- a set of candidate artifacts (`artifacts/<run>/<stage>/candidates/candidate-{1..N}.md`),
- the stage rubric skill loaded (`<stage>-rubric`), and
- every upstream `APPROVED.md` available to check alignment against.

Pair it with [[human-questionnaire]] (when you cannot reach a confident judgment) and hand its output to [[approval-protocol]] (the Approver). It is the counterpart of [[candidate-generation]]: the Creator diverges, you converge to a score.

## The scoring model

Each candidate gets a **weighted average of per-criterion sub-scores**, then a **hard upstream-alignment check** that can cap the result.

1. **Per-criterion sub-scores (0-100).** The stage rubric (`<stage>-rubric`) defines 3-6 named criteria (e.g. Golden Circle uses `clarity`, `customer_fit`, `differentiation`, `evidence`). Score each criterion independently on 0-100, judging *only* that criterion. Anchor the scale so it is reproducible:
   - **90-100** — exemplary; nothing material to improve on this criterion.
   - **80-89** — strong; minor polish only. This is the "ready" band.
   - **65-79** — workable but with a real, nameable gap. Iterate-worthy.
   - **40-64** — significant weakness; needs rework, not polish.
   - **0-39** — fails this criterion; the candidate is not viable as-is.
2. **Weights.** Each criterion carries a weight from the rubric; weights **must sum to 1.0**. If the rubric does not specify weights, weight all criteria equally and record that you did so in `rationale`. The candidate's `weighted` score = `round(Σ (criterion_score × criterion_weight))`.
3. **Upstream-alignment check (hard pass/fail, can cap).** Independently of the criteria, verify the candidate is *consistent with every approved upstream artifact* (read each upstream `APPROVED.md`). This is binary: `upstream_aligned: true|false`. A candidate that **contradicts** an upstream artifact is `false` — and a `false` here **caps the verdict at `iterate` (or `escalate_human`) regardless of how high `weighted` is.** A beautiful Lean Canvas that violates the approved Golden Circle does not pass. (Per handover principle 5, "alignment flows downhill"; final alignment authority is the Approver's, but the Reviewer must never wave through a known contradiction.)

## Procedure (mechanical)

```
1. Load the stage rubric skill → get the criteria, their weights (sum to 1.0), and band guidance.
2. Read the research brief + every upstream APPROVED.md → build the alignment checklist.
3. For each candidate-{i}.md:
   a. Score every rubric criterion 0-100 using the band anchors above. Note one concrete reason per sub-score.
   b. weighted = round(Σ criterion_score × weight).
   c. Run the upstream-alignment check → upstream_aligned true|false (cite which upstream point, if false).
   d. Set per-candidate verdict:
        - weighted >= gate AND upstream_aligned  → "ready"
        - otherwise, fixable cause                → "iterate"
        - ambiguity you cannot resolve            → mark needs_human (see step 6)
4. Pick the action across all candidates:
        - >=1 candidate "ready"   → action = approve_candidate_X (highest weighted ready candidate)
        - none ready, all fixable → action = iterate  (only if under the iteration cap)
        - cap reached OR needs_human → action = escalate_human
5. Write the review file artifacts/<run>/<stage>/review-{cycle}.md:
   - a fenced ```json block matching the schema below (parseable by dispatcher/audit), then
   - prose: per-candidate sub-score reasons, the specific deltas the Creator must fix, and the verdict rationale.
6. If you set needs_human: also emit the questionnaire via [[human-questionnaire]] and route the task to Blocked / @you.
7. Route: ready → Approver (see [[approval-protocol]]); iterate → back to Creator with the deltas; escalate → human.
```

## The exact output schema

Write this as a fenced `json` block inside `artifacts/<run>/<stage>/review-{cycle}.md` so the dispatcher and `audit.jsonl` can parse it. Reproduce this shape exactly — field names and types are load-bearing:

```json
{
  "stage": "golden-circle",
  "cycle": 2,
  "candidates": [
    {"id": 1, "criteria": {"clarity": 85, "customer_fit": 78, "differentiation": 90, "evidence": 80}, "weighted": 83, "upstream_aligned": true, "verdict": "ready"},
    {"id": 2, "criteria": {"clarity": 70, "customer_fit": 60, "differentiation": 65, "evidence": 55}, "weighted": 63, "upstream_aligned": true, "verdict": "iterate"}
  ],
  "gate": 80,
  "action": "approve_candidate_1 | iterate | escalate_human",
  "rationale": "…",
  "needs_human": false
}
```

- `criteria` keys are the stage rubric's criteria; their count and names come from `<stage>-rubric`.
- `weighted` is the rounded weighted average for that candidate.
- `gate` is the pass threshold — **always 80** unless the task file overrides it.
- `action` resolves to exactly one of `approve_candidate_X` / `iterate` / `escalate_human` (the `|` in the example shows the options; emit one concrete value).
- `needs_human` is `true` only when you are escalating because *you* cannot judge — not merely because a candidate is weak.

## The gate logic (>=80)

- **`weighted >= gate` AND `upstream_aligned: true`** → that candidate is `"ready"`; `action: approve_candidate_X` for the highest-scoring ready candidate; hand to the Approver. (Handover §4.2.)
- **`weighted < gate` and the cause is fixable** → `action: iterate`; send the candidate back to the Creator with the *specific* per-criterion deltas (not "make it better" — name the criterion, the current score, and the change that would raise it). (Handover §4.2.)
- **`upstream_aligned: false`** → never `ready`; `iterate` (content fix) or `escalate_human` (genuine strategic conflict), with the contradicting upstream point cited.

## The iteration cap (default 3 cycles → escalate)

- The Reviewer↔Creator loop is capped at **3 cycles by default** (the `cycle` field counts them; confirm/override via the task file). (Handover §4.2, §10.)
- On entering a cycle, if `cycle > cap` and still no `ready` candidate, **do not iterate again** — set `action: escalate_human`, `needs_human: true`, and emit the questionnaire ([[human-questionnaire]]). Looping forever is the failure mode the cap exists to prevent.
- Escalating because of the cap is a *legitimate, expected* outcome — not a Reviewer failure. Record in `rationale` that the cap was reached and which gap persisted across cycles.

## Non-negotiable rules

- **Never author or repair candidate content.** You score and route only; fixing is the Creator's job (handover §4.1: the Reviewer "cannot author content").
- **Never pick the final single winner.** `approve_candidate_X` is a *recommendation* to the Approver, who holds final selection authority (handover §4.1, §4.4).
- **Weights must sum to 1.0**; if you had to assume equal weights, say so in `rationale` (reproducibility — handover §3 principle 3: "confidence is explicit and logged").
- **`upstream_aligned: false` can never yield `ready`**, no matter how high `weighted` is (handover §3 principle 5).
- **Always write the JSON block**, exactly in the schema shape above, so the move is machine-parseable (handover §4.2: "write to the review file as a fenced JSON block so the dispatcher/audit can parse it").
- **Respect the iteration cap** — at the cap, escalate; do not start a 4th cycle (handover §4.2).
- **`needs_human` means "I cannot judge," not "this is bad."** A confidently-low score is `iterate`, not `escalate` (handover §3 principle 4: humans are a fallback, not a bottleneck).
- **Every sub-score needs a one-line reason** in the prose section — an unexplained number is not a review.

## Anti-patterns

- **Halo scoring** — letting one strong criterion inflate the others. Score each criterion in isolation before computing the weighted average.
- **Vague iterate feedback** — "tighten this up" gives the Creator nothing. Always: criterion + current score + the specific change.
- **Gaming the gate** — nudging a 78 to an 80 to avoid another cycle. The gate exists to catch exactly this; score honestly and let it iterate.
- **Skipping the alignment check** because the criteria scores are high. The alignment pass is independent and mandatory every cycle.
- **Escalating to a human on the first weak cycle.** Iterate first; escalate only at the cap or on true un-resolvable ambiguity.
- **Emitting prose without the JSON** (or JSON that doesn't match the schema) — it breaks the dispatcher/audit parse.

## Worked example

Stage 1 (Golden Circle), cycle 2, N=2 candidates. Rubric criteria + weights: `clarity 0.25`, `customer_fit 0.30`, `differentiation 0.25`, `evidence 0.20` (sum = 1.0). Upstream: none yet (Stage 1 is the root), so the alignment check is trivially `true`.

- **Candidate 1** — clarity 85, customer_fit 78, differentiation 90, evidence 80.
  `weighted = round(85·0.25 + 78·0.30 + 90·0.25 + 80·0.20) = round(21.25 + 23.4 + 22.5 + 16) = round(83.15) = 83`. ≥80 and aligned → **ready**.
- **Candidate 2** — clarity 70, customer_fit 60, differentiation 65, evidence 55.
  `weighted = round(70·0.25 + 60·0.30 + 65·0.25 + 55·0.20) = round(17.5 + 18 + 16.25 + 11) = round(62.75) = 63`. <80, cause is fixable (weak customer_fit + thin evidence) → **iterate** deltas for the Creator.

Action: `approve_candidate_1` (the highest-scoring ready candidate). The review file carries the JSON block above plus prose: for candidate 1, why each sub-score landed where it did; for candidate 2, the named deltas ("customer_fit 60: the 'How' doesn't tie to a real customer pain — ground it in a brief-cited pain; evidence 55: three claims are unsourced — cite or flag as assumption"). `needs_human: false`. Hand candidate 1 to [[approval-protocol]].
