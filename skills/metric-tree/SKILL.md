---
name: metric-tree
description: >-
  How to build an input-metric / driver tree that hangs off a single top metric, and how to
  tell leading from lagging metrics. Covers decomposing a top metric (e.g. a North Star) into
  the few independent input metrics that causally drive it, choosing leading indicators over
  lagging outcomes, and testing inputs for actionability and gameability. Used by the Stage 4
  North Star researcher and the Stage 5 OKR researcher (north-star-researcher, okr-researcher).
  Read it whenever you must map what drives a metric, build a driver tree, or pick the inputs an
  OKR's key results should target. Trigger words: input metric tree, driver tree, leading vs
  lagging, North Star inputs, metric decomposition, what drives this metric, actionable metric.
---

# Metric tree (input / driver decomposition)

## When to use this

Use this skill when you are the `north-star-researcher` (Stage 4) mapping the input metrics that drive a candidate North Star, or the `okr-researcher` (Stage 5) deciding which inputs the key results should move. It gives you a repeatable way to decompose **one top metric** into the small set of **input (driver) metrics** that causally produce it, and to keep those inputs *leading* (you can act on them now) rather than *lagging* (you only learn the result later).

It pairs with `north-star-method` / `okr-method` (the stage theory) and `evidence-sourcing` (every driver relationship you assert is a claim to verify or flag). This skill is about the *structure* of metrics; the stage skills own the rest.

## Leading vs lagging — the distinction everything hangs on

- **Lagging metric** — measures an *outcome after the fact*. It tells you whether you succeeded, but you cannot act on it directly. Revenue, churn, retention-90d, ARR. The North Star itself is usually a *leading* value-capture metric, but the business outcomes it predicts (revenue) are lagging.
- **Leading metric** — measures *behavior or activity that precedes and predicts* the outcome. You can move it this week and see the lagging metric respond later. "Weekly active teams that completed onboarding", "messages sent per active user", "appointments booked per clinic per week".

A good input tree is built from **leading** metrics: things teams can influence now whose movement *predicts* the top metric. A tree full of lagging metrics is a scoreboard, not a steering wheel — it tells you the result but gives you nothing to pull on.

| Property | Leading | Lagging |
|---|---|---|
| Timing | precedes the outcome | follows the outcome |
| Actionable this period? | yes | no |
| Use | steer (OKR key results target these) | confirm (North Star / business results) |
| Risk | weaker correlation if chosen badly | none, but un-steerable |

## How an input tree hangs off a top metric

A metric tree is a shallow causal decomposition with the top metric at the root:

```
                 TOP METRIC  (e.g. North Star: "weekly value-moments delivered")
                      │
        ┌─────────────┼─────────────┐
        ▼             ▼             ▼
   INPUT 1        INPUT 2        INPUT 3          ← the few leading drivers
 (breadth)       (depth)       (efficiency)         that multiply/sum to the top
        │             │
     ┌───┴───┐     ┌───┴───┐
     ▼       ▼     ▼       ▼
  sub-driver  …   sub-driver …                    ← optional second level, only if
                                                    it changes what a team would DO
```

Three structural facts:

1. **The root is exactly one metric.** A tree with two roots is two trees; the North Star is singular by design (Stage 4 produces one).
2. **Inputs combine into the root by a stated relationship.** Make the math explicit — additive ("North Star = sum of inputs"), multiplicative ("= reach × activation × frequency × value-per-event"), or a funnel. If you cannot state how the inputs roll up to the root, the tree is decoration.
3. **Keep it shallow and few.** 3–5 first-level inputs is the target. Decompose a second level *only* when it changes what a team would actually do; otherwise stop. (Mirrors the squad's MVP-for-tooling discipline — handover §3 principle 6 — applied to metrics.)

## Tests every input metric must pass

For each candidate input, check:

- **Causal, not just correlated.** Moving the input plausibly *moves the root* — not merely co-moves with it. State the causal story.
- **Leading.** It precedes the outcome and is actionable this period (see table above).
- **Independent-ish.** The few inputs shouldn't be three names for the same thing; each should be a distinct lever.
- **Measurable now (or near-now).** A driver you cannot instrument is an aspiration, not an input — flag it as an open question.
- **Hard to game without delivering value.** If a team can pump the input without the root (or customer value) actually rising, the metric is gameable — note it; the Reviewer scores gameability (handover §6, Stage 4 rubric: "gameability").
- **Tied to delivered customer value.** Especially for the North Star tree — inputs should ladder up to value the customer experiences, not internal vanity activity.

## Procedure

1. **Fix the root.** State the single top metric and what value it captures (for Stage 4, the candidate North Star; for Stage 5, the approved North Star).
2. **List candidate drivers.** Brainstorm the leading behaviors/activities that plausibly produce the root.
3. **State the roll-up relationship.** Write how the inputs combine into the root (sum / product / funnel). This forces you to keep only inputs that actually contribute.
4. **Run each candidate through the tests** (causal, leading, independent, measurable, gameability, value-tied). Drop or flag failures.
5. **Keep 3–5 first-level inputs.** Add a second level only where it changes a team's action.
6. **Source every causal link** per `evidence-sourcing` — "input X drives root" is a claim (VERIFIED with data, or flagged ASSUMPTION). Unmeasurable drivers go to open questions.
7. **Hand off:** for Stage 4, the tree is part of the North Star candidate; for Stage 5, the leading inputs become the targets the OKR key results move (every KR should trace to a node in this tree).

## Non-negotiable rules

- **One root metric per tree.** Two roots means you have not decomposed a single top metric. *(Source: handover §5 — Stage 4 produces one North Star + its input-metric tree.)*
- **Build the tree from leading metrics; reserve lagging metrics for the root/outcome.** A tree of lagging metrics cannot be steered. *(Source: handover §6 Stage 4 rubric — "leading-vs-lagging quality"; this skill.)*
- **State the roll-up relationship explicitly (sum / product / funnel).** An input that cannot be shown to contribute to the root does not belong. *(Source: this skill — causal decomposition, not a metric list.)*
- **Test every input for gameability and value-tie.** An input a team can pump without delivering value is a defect the Reviewer will flag. *(Source: handover §6 Stage 4 rubric — "gameability"; principle "capture delivered customer value".)*
- **Source every causal link or flag it.** "X drives the root" is a factual claim. *(Source: project lesson L-008 / `evidence-sourcing`.)*
- **Keep it shallow and few (3–5 first-level inputs).** Over-decomposition is the metric version of over-building. *(Source: handover §3 principle 6 — MVP for tooling.)*

## Anti-patterns

- **A tree of lagging outcomes.** "Revenue → ARR → LTV" gives a team nothing to do this week. Decompose to the leading behaviors that *cause* revenue.
- **Correlation dressed as a driver.** Including a metric that moves *with* the root but isn't a lever (e.g. "weather" for an outdoor app) clutters the tree without steering anything.
- **No roll-up math.** Listing five inputs without saying how they produce the root — a wish list, not a tree.
- **Gameable inputs.** "Number of notifications sent" as a driver of an engagement North Star — teams will spam to hit it while value drops. Choose value-tied behaviors.
- **Over-decomposing.** A five-level tree no team can hold in their head. Stop at the level that changes action.
- **Unmeasurable drivers asserted as real.** Putting "customer delight" in the tree with no instrument. Either operationalize it or flag it as an open question.

## Worked example — input tree for a Stage 4 North Star candidate (run `acme`)

Top metric (candidate North Star): **"Confirmed appointments kept per clinic per week"** — captures the value Acme actually delivers (a clinic running its schedule, no-shows down).

Roll-up relationship (funnel × frequency):

```
 NORTH STAR: Confirmed appointments KEPT / clinic / week
        = active clinics × appts booked per clinic/wk × confirmation rate × show rate
        │
   ┌────────────────┬──────────────────┬───────────────────┐
   ▼                ▼                  ▼                   ▼
 Active clinics  Appts booked/clinic  Confirmation rate   Show rate
 (breadth,       (engagement,         (% appts where      (% confirmed
  leading)        leading)             reminder confirmed)  appts attended)
```

Testing the inputs:

- *Active clinics* — leading, causal (more clinics → more kept appts), measurable, value-tied. Keep.
- *Appts booked per clinic/week* — leading, actionable (onboarding + UX move it), measurable. Keep.
- *Confirmation rate* — leading, directly the lever Acme's reminders pull; **watch gameability**: a clinic could auto-confirm without the patient really confirming — note the gameability flag for the Reviewer.
- *Show rate* — closer to a lagging outcome but still pre-revenue and the true value signal (a kept appointment); keep as the bottom of the funnel.
- Rejected: *"reminders sent"* — gameable (spam) and not value-tied; dropped, noted as an anti-pattern.

Open questions flagged: confirmation rate's causal link to show rate is asserted from two clinic interviews (tier B) — recorded per `evidence-sourcing`, not treated as proven.

Hand-off to Stage 5: the `okr-researcher` now has four leading inputs to target. A key result like *"lift confirmation rate from 55% → 75% in Q3"* traces to a node in this tree — exactly the North-Star traceability the OKR reviewer checks (handover §6, Stage 5 rubric).
