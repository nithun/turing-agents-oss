---
name: mvp-scoping
description: >-
  How the lean-canvas-creator derives an MVP definition from a Lean Canvas in Stage 3 —
  the riskiest-assumption-first method that scopes the smallest experiment to falsify the
  single biggest unknown, not "phase 1 of the product." Covers listing the canvas's
  load-bearing assumptions, ranking them by risk (impact × uncertainty), picking the MVP
  type (concierge, Wizard-of-Oz, landing page, single-feature, fake door), and writing a
  falsifiable success metric with a kill/continue threshold. Read it when you are the
  lean-canvas-creator turning a candidate canvas into an MVP. Trigger words: MVP, minimum
  viable product, riskiest assumption, smallest experiment, concierge, Wizard of Oz,
  fake door, validation test, kill/continue threshold, build-measure-learn.
---

# MVP scoping (riskiest-assumption-first)

## When to use this

Load this when you are the `lean-canvas-creator` and have a candidate Lean Canvas in hand and need to derive its **MVP definition**. It operationalizes the theory in [[lean-canvas-method]] ("the MVP tests the riskiest assumption, not a feature subset"). Use it inside the [[lean-canvas-authoring]] procedure (step 3). The MVP definition is part of each candidate and is scored under the `mvp_focus` criterion of [[lean-canvas-rubric]].

Do not use this skill to fill the canvas (that is [[lean-canvas-authoring]]) or to score the MVP (that is [[lean-canvas-rubric]]). This is the scoping method.

## The core idea: an MVP is an experiment, not a small product

An MVP's purpose is **learning, not shipping.** It is the smallest thing you can build (often *not* software) to get a real-world yes/no on your biggest unknown. The framing comes from Maurya's lean loop (Build → Measure → Learn) and Ries's MVP: spend the least to retire the most risk. The wrong mental model — "MVP = a stripped-down version 1 of the full product" — leads teams to build for months before learning anything. The right model: *what is the cheapest test that could prove me wrong fastest?*

## Procedure (mechanical)

```
1. Enumerate the canvas's load-bearing assumptions. Pull from every block, but the usual suspects:
   - Problem:    "this problem is real and painful enough to act on"
   - Segment:    "this specific segment has it (not 'everyone')"
   - Switching:  "they will switch from their existing alternative"
   - Solution:   "our solution actually resolves the problem"
   - Channel:    "we can reach them at viable cost"
   - Revenue:    "they will pay (this much)"
2. Score each assumption on two axes (High / Med / Low):
   - impact-if-wrong: does the whole model collapse if this is false?
   - uncertainty:     how unproven is it right now? (a VERIFIED brief claim is low uncertainty)
   risk = impact-if-wrong × uncertainty. Rank; the top one is the assumption under test.
3. Pick the MVP type that tests that assumption with the least build (see the menu below).
4. Define the experiment:
   - the artifact (what you actually make/run),
   - the success metric (one primary number),
   - the kill/continue threshold (the decision rule, set BEFORE running),
   - the time/cost box (how long, roughly how cheap),
   - what it deliberately does NOT build.
5. Sanity-check: could a cheaper test answer the same question? If yes, use that instead.
6. Write the MVP definition block into the candidate (template in lean-canvas-authoring).
```

## Risk-ranking the assumptions

Build the matrix explicitly so the choice is defensible (and the Reviewer can check it):

| Assumption | Impact-if-wrong | Uncertainty | Risk | Rank |
|---|---|---|---|---|
| Problem painful enough to switch | High | High | **Highest** | 1 |
| Willingness to pay $X | High | Med | High | 2 |
| Channel CAC viable | Med | High | Med-High | 3 |
| Solution resolves problem | High | Low (validated upstream) | Med | 4 |

The **top-ranked** assumption is what the MVP tests. If two tie, prefer the one whose failure invalidates the most of the canvas. A VERIFIED upstream fact (from [[evidence-sourcing]]) has *low* uncertainty even if high impact — don't waste the MVP re-testing something the brief already proved.

## The MVP-type menu (pick the cheapest that fits the assumption)

| MVP type | What it is | Best for testing |
|---|---|---|
| **Landing page / fake door** | A page describing the offer with a signup or "buy" button that leads to a waitlist. | Demand + value-prop resonance + channel CAC. |
| **Concierge** | You manually deliver the service to a few customers, no automation. | "Is the problem real and our solution valued?" (problem/solution fit). |
| **Wizard of Oz** | A real front-end, but humans do the work behind the curtain. | Solution fit + workflow, before building the engine. |
| **Single-feature (piecemeal)** | Ship only the one feature that addresses problem #1. | "Does the core solution drive the key metric?" |
| **Pre-order / smoke test** | Take real money/commitment before building. | Willingness to pay (the strongest signal). |

Default bias for a Stage 3 product with unproven problem/solution fit: **concierge or landing page** — they test the riskiest (problem/demand) assumptions with essentially no engineering.

## Writing a falsifiable threshold (the part people skip)

An MVP without a pre-committed decision rule is theater — any result can be rationalized. Write the threshold **before** running:

```
Metric: no-show rate reduction across 5 concierge clinics over 4 weeks.
Continue if: average no-show reduction ≥ 30% AND ≥3 of 5 clinics say they'd pay to keep it.
Kill/pivot if: < 15% reduction OR < 2 clinics willing to pay.
(Between thresholds → inconclusive; extend or redesign the test, do not green-light.)
```

The threshold must be: a single primary metric, a number, and a decision (continue / kill / pivot) — set in advance.

## Non-negotiable rules

- **The MVP tests the single riskiest assumption — not a feature subset.** Rank by impact × uncertainty and target #1. *(Source: handover §6 — "riskiest-assumption-first scope"; [[lean-canvas-method]].)*
- **State a falsifiable success metric and a kill/continue threshold, set before running.** No threshold → not an MVP, just a build. *(Source: this skill; lean Build-Measure-Learn.)*
- **Prefer the cheapest test that answers the question** (concierge / landing page over a built product when fit is unproven). *(Source: this skill's MVP menu.)*
- **Do not re-test VERIFIED upstream facts.** Low-uncertainty assumptions are not the riskiest; spend the MVP on the real unknown. *(Source: [[evidence-sourcing]] tiers; risk = impact × uncertainty.)*
- **State explicitly what the MVP does NOT build.** The cut scope is as load-bearing as the kept scope. *(Source: [[lean-canvas-authoring]] template.)*
- **The MVP must stay inside the upstream constraints.** A test that violates the Golden Circle How (e.g. a high-touch concierge when the How is "self-serve mobile") tests the wrong thing or signals a canvas conflict. *(Source: [[product-strategy-foundations]] downhill map.)*

## Anti-patterns

- **"MVP = phase 1."** Scoping a smaller build of the whole product instead of an experiment. If it does not retire a specific risk, it is not an MVP.
- **No kill criterion.** Running the test, then deciding what "success" meant afterward — guarantees a false positive.
- **Testing the easy assumption.** Building the part you already know works because it is comfortable, while the real unknown (will they switch? will they pay?) goes untested.
- **Gold-plating the experiment.** Building automation, billing, and polish into a test that a manual concierge would have answered in a week.
- **Vanity success metric.** "We got 500 signups" with no link to the assumption under test, and no threshold.
- **Ignoring the upstream How.** An MVP whose delivery mode contradicts the Golden Circle's stated approach.

## Worked example — Acme candidate 1 MVP

Canvas assumptions and risk ranking:

| Assumption | Impact | Uncertainty | Risk | Rank |
|---|---|---|---|---|
| Solo clinics will switch from free phone reminders to a paid app to cut no-shows | High | High | Highest | 1 |
| They'll pay $49/mo | High | Med | High | 2 |
| Automated reminders actually cut no-shows | High | Med | Med-High | 3 |

Top assumption (#1) bundles "problem painful enough" + "will switch" + reminders work. Cheapest test that hits it: **concierge** — manually run reminder calls/texts for 5 clinics for 4 weeks (no app yet).

MVP definition:
- **Riskiest assumption:** solo clinics will adopt and value automated reminders enough to switch and pay.
- **Smallest test:** concierge reminder service for 5 recruited clinics, run by hand.
- **Success metric + threshold:** avg no-show reduction over 4 weeks; **continue if ≥30% reduction and ≥3/5 say they'd pay; kill/pivot if <15% or <2 willing to pay.**
- **Does NOT build:** the app, billing, the dashboard, any automation — all deferred until fit is proven.

This MVP stays inside the GC How ("radically simple" — manual concierge is fine for a test; it just must not promise enterprise-grade complexity), tests the #1 unknown, and has a pre-committed kill rule. It scores well on `mvp_focus` in [[lean-canvas-rubric]] precisely because it targets the riskiest assumption with the least build and a falsifiable threshold.
