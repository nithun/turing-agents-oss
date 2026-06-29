---
name: okr-method
description: >-
  The OKR methodology (Objectives and Key Results) for Stage 5 of the product-strategy
  pipeline — what an Objective is, what a Key Result is, the outcome-not-output rule, the
  ambitious-not-impossible calibration, and how an OKR set traces back to the approved North
  Star and its input-metric tree. Use whenever you work on a Stage 5 OKR task (okr-researcher,
  okr-creator, okr-reviewer, okr-approver) and need the theory the artifact must obey: what
  makes a Key Result measurable, why KRs target leading inputs not vanity activity, and how the
  whole set ladders up to the North Star. Trigger words: OKR, objective, key result, KR,
  outcome vs output, North Star traceability, measurable goal, quarterly goals, OKR set.
---

# OKR method (Objectives and Key Results — the Stage 5 theory)

This is the **methodology** skill for the final stage of the product-strategy pipeline. It encodes what OKRs *are* and the rules an OKR set must satisfy. The [[okr-authoring]] skill turns this theory into the procedure the Creator follows to write the artifact; the [[okr-rubric]] skill turns the same rules into scored criteria the Reviewer/Approver apply. Read this first — authoring and rubric both assume it.

OKRs (popularized by Andy Grove at Intel and John Doerr's *Measure What Matters*) answer two questions:
- **Objective** — *Where do we want to go?* A qualitative, inspirational, time-bound direction.
- **Key Results** — *How do we know we got there?* 2–4 quantitative, verifiable outcomes per Objective that measure progress toward it.

Stage 5 is the bottom of the "alignment-downhill" pipeline (handover §5): the OKR set is the operational expression of everything above it. It is the only stage whose artifact is meant to be *acted on this period* — the North Star says what value to maximize, the OKR set says what we will move *this quarter* to do it.

## When to use this

Use it on any Stage 5 OKR task, whatever your role:
- **Researcher** — to know what raw material a good OKR set needs (objective themes, candidate measurable results, baselines) before gathering it. Pair with [[metric-tree]] (the leading inputs the KRs will target) and [[evidence-sourcing]].
- **Creator** — as the theory behind [[okr-authoring]]; you cannot author a sound OKR set without the outcome-not-output and traceability rules below.
- **Reviewer / Approver** — as the ground truth the [[okr-rubric]] criteria are derived from; when a candidate fails a criterion, this skill says *why* the rule exists.

The upstream input is the **approved North Star + its input-metric tree** (`artifacts/<run>/north-star/APPROVED.md`), plus every earlier `APPROVED.md` (Golden Circle, VPC, Lean Canvas/MVP). The output is an OKR set traced to the North Star (handover §5, §6 Stage 5).

## Anatomy of an OKR set

```
NORTH STAR (approved, Stage 4)  ── the metric the whole set ladders up to
        │
        ▼
OBJECTIVE 1  (qualitative, inspirational, time-bound)
   ├─ KR 1.1  (measurable outcome: metric, baseline → target, by when)
   ├─ KR 1.2  (measurable outcome …)
   └─ KR 1.3  (measurable outcome …)            ← 2–4 KRs per Objective
OBJECTIVE 2  (qualitative …)
   ├─ KR 2.1 …
   └─ KR 2.2 …
        ⋮                                        ← 2–4 Objectives per set (period)
```

Defaults for a Stage 5 set (confirm/override via the task file): **2–4 Objectives**, each with **2–4 Key Results**. More than ~5 Objectives means the period has no priorities; more than ~4 KRs per Objective means the Objective is overloaded.

## The Objective — direction, not a number

A good Objective is:
- **Qualitative and inspirational** — it states a *direction worth pursuing*, in plain language a team rallies behind. ("Become the clinic's most trusted scheduling tool.") It is **not** itself a metric — the metrics live in the KRs.
- **Time-bound** — scoped to the period (typically a quarter). An open-ended Objective is a mission statement, not an OKR.
- **Owned and actionable** — the team can plausibly move it with the work available this period.
- **Laddered to the North Star** — pursuing the Objective should advance the North Star (directly, or via a node in its input-metric tree). An Objective that doesn't serve the North Star is off-strategy.

## The Key Result — a measurable outcome, never an output

This is the load-bearing distinction of the whole methodology.

- **Outcome (correct)** — a change in the *world / customer / metric* that signals the Objective was achieved. "Lift appointment-confirmation rate from 55% → 75%." "Reduce 30-day churn from 8% → 5%." You could hit it many ways; it measures the *result*, not the activity.
- **Output (wrong)** — a *thing you ship or do*. "Launch the reminders v2 feature." "Run 10 customer interviews." Outputs are tasks; they can be 100% complete while the Objective is no better off. A KR phrased as an output is the single most common OKR defect.

Every Key Result must therefore carry, explicitly:

1. **A metric** — the named quantity that moves.
2. **A baseline** — where it is *now* (from the Researcher's gathered baselines; if unknown, flagged per [[evidence-sourcing]] — a KR with no baseline is unverifiable).
3. **A target** — where it should be by period end.
4. **A timeframe** — the period the target is measured in.
5. **A trace** — the North Star node (or input-metric-tree driver) this KR moves (handover §6 Stage 5: "traced to the North Star").

A KR you cannot grade 0–100% at period end with a single number is not a Key Result — it is an aspiration or a task.

## Outcome KRs vs. the few legitimate output/milestone KRs

Pure outcome KRs are the default and the bulk of a sound set. A *small* number of **milestone KRs** (binary "did we ship X by date Y") are acceptable only when an outcome genuinely cannot be measured within the period (e.g. a foundational capability whose value shows up next quarter). Treat these as the exception: if most KRs in a candidate are milestones, the set is an output plan wearing OKR clothing, and the [[okr-rubric]] will score it down on `outcome_focus`.

## Ambitious, not impossible — calibration

OKRs are deliberately set to *stretch*. The classic calibration:
- **Committed / roadmap OKRs** — expected to hit ~100%; used for must-deliver commitments.
- **Aspirational / stretch OKRs** — designed so ~70% attainment is a *success*; if a team routinely hits 100%, the targets were sandbagged.

A Stage 5 set should be **ambitious but grounded**: targets that are a real stretch from the baseline yet defensible from evidence (market data, the input-metric tree's leverage, comparable benchmarks). Two failure modes the rubric catches:
- **Sandbagging** — targets a hair above baseline; safe and worthless.
- **Fantasy** — targets with no path from the baseline and no evidence; demoralizing and un-actionable.

## North-Star traceability — the alignment that defines this stage

Because OKRs sit at the bottom of the pipeline, their *defining* alignment check is upward to the North Star:

- Every **Objective** advances the North Star (directly or via an input-metric).
- Every **Key Result** moves a **node in the approved North Star's input-metric tree** (handover §5/§6; this is exactly what [[metric-tree]] hands Stage 5). A KR that moves a metric *not* in the tree is either off-strategy or reveals the tree was incomplete — flag it, don't smuggle it in.
- The set as a whole, if fully achieved, plausibly moves the North Star this period.

This is also why the [[okr-rubric]]'s upstream-alignment pass is hard: a flawless-looking OKR set that targets metrics the North Star doesn't care about fails, no matter how crisp the KRs (handover §3 principle 5, "alignment flows downhill").

## Non-negotiable rules

- **Key Results are outcomes, not outputs.** "Launch X" / "build Y" / "run N interviews" are tasks, not KRs. *(Source: OKR methodology — Doerr, *Measure What Matters*; handover §6 Stage 5: "outcome-not-output".)*
- **Every KR is measurable: metric + baseline + target + timeframe.** A KR you cannot grade with one number at period end is not a KR. *(Source: handover §6 Stage 5: "measurable"; this skill.)*
- **Every KR traces to a node in the approved North Star's input-metric tree.** A KR moving an off-tree metric is off-strategy or exposes a tree gap — flag, don't hide. *(Source: handover §5/§6 Stage 5: "traced to the North Star"; [[metric-tree]].)*
- **Objectives are qualitative and time-bound; the numbers live in the KRs.** An Objective that is itself a metric has swallowed its KRs. *(Source: OKR methodology; this skill.)*
- **Ambitious, not impossible.** Stretch from the baseline with an evidence-backed path; reject sandbagging and fantasy. *(Source: handover §6 Stage 5: "ambitious-not-impossible"; this skill.)*
- **2–4 Objectives, 2–4 KRs each (default).** More means no priorities / overloaded Objectives. *(Source: this skill; confirm via task file.)*
- **Baselines and targets are claims — source or flag them.** An unsourced target is a guess. *(Source: project lesson on evidence; [[evidence-sourcing]].)*

## Anti-patterns

- **Output KRs.** "Ship the new reminders flow." It can be 100% done while confirmation rate (the actual goal) is flat. Phrase the *outcome*: "confirmation rate 55% → 75%."
- **Vanity-metric KRs.** "Total registered users" / "page views" — moves without value moving. Target a value-tied node in the North Star tree instead.
- **The metric-as-Objective.** Objective = "Increase confirmation rate to 75%." That's a KR; the Objective should name the *direction* ("Make every booked appointment one the patient actually keeps").
- **Unmeasurable KRs.** "Improve customer happiness." No metric, no baseline — ungradeable. Operationalize it (e.g. NPS, a confirmation-rate proxy) or drop it.
- **Off-tree KRs.** A KR moving a metric absent from the North Star's input tree — either off-strategy or the tree is wrong; either way, flag it for the Reviewer/Approver, don't paper over it.
- **A wall of OKRs.** 7 Objectives × 5 KRs is a backlog, not a focus. Cut to the few that move the North Star most.
- **Sandbagged targets.** Baseline 55%, target 57%. Safe and pointless; set a real stretch.

## Worked example (run `acme`)

Upstream approved North Star (Stage 4): **"Confirmed appointments kept per clinic per week"**, with input-metric tree nodes: *active clinics*, *appts booked per clinic/week*, *confirmation rate*, *show rate* (see the [[metric-tree]] worked example).

A sound Stage 5 Objective + KRs traced to that tree:

> **Objective 1 — "Make every booked appointment one the patient actually keeps."** (qualitative, inspirational, quarter-bound; advances the North Star via the *confirmation rate* and *show rate* tree nodes.)
> - **KR 1.1** — Lift confirmation rate from **55% → 75%** by end of Q3. *(metric: confirmation rate; baseline 55% from product analytics, tier-A; target 75%, evidence: two reminder-flow A/B tests projected; trace: `confirmation rate` node.)*
> - **KR 1.2** — Raise show rate from **82% → 90%** by end of Q3. *(trace: `show rate` node.)*
> - **KR 1.3** — Increase appts booked per active clinic per week from **24 → 30**. *(trace: `appts booked per clinic/week` node.)*

Why it's a good set: each KR is an *outcome* (a metric moving), each has metric + baseline + target + timeframe, each traces to a North Star input node, the Objective is a direction not a number, and the targets are a real stretch with cited evidence. Contrast the defect the Creator must avoid — KR 1.1 written as **"Launch reminders v2"** (an output: shippable while confirmation rate stays at 55%). The [[okr-authoring]] skill operationalizes this example into the writing procedure; the [[okr-rubric]] scores exactly these properties (`measurability`, `outcome_focus`, `ambition_calibration`, `northstar_traceability`).
