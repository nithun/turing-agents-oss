---
name: lean-canvas-method
description: >-
  The methodology skill for Stage 3 of the product-strategy pipeline — Ash Maurya's
  Lean Canvas (the 9 blocks) and the riskiest-assumption-first logic that turns a
  canvas into an MVP. Explains what each of the nine blocks means, the order to fill
  them, how the blocks must hang together, and how the Lean Canvas differs from a
  Business Model Canvas. Read it whenever you are the lean-canvas-researcher (to know
  what inputs the nine blocks need) or the lean-canvas-creator (to know the theory
  behind the artifact you author). Trigger words: lean canvas, Maurya, 9 blocks,
  business model, problem-solution fit, unfair advantage, existing alternatives,
  key metrics, MVP, riskiest assumption, Stage 3 method.
---

# Lean Canvas method (Maurya — the 9 blocks)

## When to use this

Load this skill when you are working **Stage 3 (Lean Canvas → MVP)** of the product-strategy pipeline as the Researcher (gathering the nine-block inputs) or the Creator (authoring candidate canvases). It is the *theory* layer: it tells you what each block means and how the blocks constrain each other. The companion skills are [[lean-canvas-authoring]] (the mechanical "how the Creator writes the canvas + MVP") and [[lean-canvas-rubric]] (how the Reviewer scores it). Read [[product-strategy-foundations]] first so you know what Stage 1 (Golden Circle) and Stage 2 (VPC) already decided.

Do not use this skill to score a canvas (that is [[lean-canvas-rubric]]) or to do the step-by-step authoring (that is [[lean-canvas-authoring]]). This is the methodology.

## Why the Lean Canvas (and not a Business Model Canvas)

Ash Maurya adapted Osterwalder's Business Model Canvas into the **Lean Canvas** specifically for *early-stage, high-uncertainty* products. It swaps four "established business" blocks (Key Partners, Key Activities, Key Resources, Customer Relationships) for four **risk-first** blocks: **Problem**, **Solution**, **Key Metrics**, **Unfair Advantage**. The point is to make the *riskiest unknowns* the first things on the page, because in a new venture the biggest risk is building something nobody wants — not operational logistics. Every block on the Lean Canvas is there to surface or retire a risk.

## The nine blocks

| # | Block | The question it answers | Bound by upstream |
|---|---|---|---|
| 1 | **Problem** | The top 1–3 problems the customer has, plus the **existing alternatives** they use today. | Must be problems of the VPC's profiled segment (Stage 2 jobs/pains). |
| 2 | **Customer Segments** | Who has the problem; name the **primary** segment and any early adopters. | The VPC's primary segment is the default; deviating needs a logged reason. |
| 3 | **Unique Value Proposition (UVP)** | A single, clear, compelling message that states why you are different and worth buying. | Must restate the Stage 2 VPC value proposition; must express the Golden Circle How/What. |
| 4 | **Solution** | The smallest set of features that addresses each top problem (one bullet per problem). | Must map to the VPC pain relievers / gain creators. |
| 5 | **Channels** | The paths to reach the customer (free + paid). | Must be consistent with the Golden Circle How (e.g. "mobile-first" forbids a heavy-touch channel). |
| 6 | **Revenue Streams** | How the product makes money (model + rough pricing). | Should not contradict the segment's confirmed willingness-to-pay; flag if it rests on an assumption. |
| 7 | **Cost Structure** | The main costs to operate and acquire customers. | — |
| 8 | **Key Metrics** | The few numbers that tell you the business is working (the activities that matter). | These foreshadow Stage 4's North Star and inputs — keep them value-capturing, not vanity. |
| 9 | **Unfair Advantage** | What cannot be easily copied or bought (real moat, not a feature). | Often rooted in the Golden Circle Why/How. |

### The blocks must cohere
The canvas is not nine independent boxes — it is one argument. The coherence relationships you must preserve:

- **Problem ⟷ Solution** are paired one-to-one: every top problem has a solution bullet, and every solution bullet addresses a stated problem. A solution with no problem is feature creep; a problem with no solution is an admitted gap.
- **Problem ⟷ Customer Segment**: the problems are *this segment's* problems. Generic "everyone has this problem" is a red flag.
- **UVP ⟷ Problem #1 + Unfair Advantage**: the UVP should speak to the highest-priority problem and hint at why you specifically can win.
- **Channels ⟷ Customer Segment**: the channels actually reach the named segment and early adopters.
- **Revenue − Cost**: a plausible (even if rough) path to the streams exceeding the structure; if not, that *is* the riskiest assumption.
- **Key Metrics ⟷ the whole model**: they measure whether the problem→solution→revenue loop is working.

## Filling order (Maurya's sequence)

Do **not** fill left-to-right top-to-bottom. Fill in the order that follows the customer and the risk:

```
1. Customer Segments + Problem  (paired — who, and their top problems + existing alternatives)
2. Unique Value Proposition     (the single message that follows from problem #1)
3. Solution                     (smallest features per problem)
4. Channels                     (how you reach the segment)
5. Revenue Streams + Cost       (the money model)
6. Key Metrics                  (what tells you it works)
7. Unfair Advantage             (filled last — it is the hardest and most honest box)
```

Unfair Advantage is deliberately last because it is the box people fake — fill it only after the rest forces honesty about what is actually defensible.

## From canvas to MVP — the riskiest-assumption-first logic

A Lean Canvas is a set of *untested assumptions*. The MVP is not "the smallest version of the whole product" — it is **the smallest thing that tests the single riskiest assumption on the canvas.** The method:

1. List the canvas's load-bearing assumptions (usually: the problem is real and painful; this segment will switch from its existing alternative; they will pay; you can reach them through the channel).
2. Rank by **risk = impact-if-wrong × uncertainty**. The riskiest is usually the **problem/solution-fit** assumption ("do they have this problem badly enough to switch?"), not a build-scale assumption.
3. The MVP is scoped to **falsify the top assumption with the least build.** It often is not code at all (a concierge test, a landing page, a manual back-end). The MVP definition states: the assumption under test, the smallest artifact that tests it, the metric that would confirm/deny it, and the kill/continue threshold.

This is the bridge [[mvp-scoping]] operationalizes; the *theory* — MVP tests the riskiest assumption, not "phase 1 of the product" — lives here.

## Non-negotiable rules

- **All nine blocks are filled or explicitly flagged.** A blank block is a hidden assumption; if you cannot fill one, write what is missing and why (route it to open questions), never leave it silently empty. *(Source: handover §5 — the artifact is "Lean Canvas (9 blocks)".)*
- **Problem and Solution are paired one-to-one.** No solution without a problem; no top problem without a solution bullet. *(Source: Maurya — problem/solution fit is the core of the canvas.)*
- **The Problem block names existing alternatives.** "What do they do today?" is mandatory — a problem with no current workaround is usually not a real problem. *(Source: handover §6 Stage 3 researcher row — "problem + existing alternatives".)*
- **The UVP restates the VPC value proposition and expresses the Golden Circle.** It is not a fresh tagline invented at Stage 3. *(Source: handover §3 principle 5; [[product-strategy-foundations]] downhill map.)*
- **The MVP tests the riskiest assumption, not a feature subset.** Scope it to falsify the top unknown with the least build. *(Source: handover §6 — "derive an MVP definition … riskiest-assumption-first scope".)*
- **Unfair Advantage must be a real moat, not a feature.** "Great UX" or "first to market" are not unfair advantages. *(Source: Maurya — unfair advantage = "cannot be easily copied or bought".)*

## Anti-patterns

- **Solution-first canvas.** Starting from the feature you want to build and reverse-engineering a problem. Fill Problem + Segment first, always.
- **Vanity Key Metrics.** "Total signups" or "page views" that go up regardless of whether the model works. Pick metrics that move only when the problem→solution→revenue loop actually works.
- **MVP = "version 1 of the full product."** That is a build plan, not an MVP. The MVP exists to retire risk cheaply; if it does not test an assumption, it is not an MVP.
- **Faking the Unfair Advantage.** Listing a feature, a roadmap item, or "our team is great." If a competitor with money could copy it next quarter, it is not unfair.
- **Generic problems.** "Businesses need to be more efficient." Ground every problem in the VPC's profiled segment and its existing alternatives.
- **Ignoring existing alternatives.** If the canvas does not say what the customer does today, the switching-cost risk is invisible.

## Worked example — Acme clinic scheduling (Stage 3)

Upstream givens (read from `artifacts/acme/golden-circle/APPROVED.md` and `.../vpc/APPROVED.md`): GC Why "small clinics deserve enterprise-grade scheduling"; GC How "radically simple, mobile-first"; VPC primary segment "solo-practitioner clinics"; top pain "no-show revenue loss"; promised gain creator "automated reminders."

A coherent candidate canvas (abbreviated):
- **Customer Segments:** solo-practitioner clinics (early adopters: single-doctor dental practices).
- **Problem:** (1) patients no-show, losing 8–12% of revenue; (2) front-desk staff waste hours on manual reminder calls; (3) existing tools are enterprise-priced and complex. **Existing alternatives:** phone-call reminders, sticky notes, full PMS suites they can't afford.
- **UVP:** "Enterprise-grade scheduling that fits in your pocket — automated reminders that end no-shows, set up in ten minutes." (Restates the VPC value prop; expresses the mobile-first How.)
- **Solution:** (1) automated SMS/email reminders; (2) one-tap reschedule link; (3) a 10-minute mobile onboarding.
- **Channels:** app stores, dental-association newsletters, word of mouth (all light-touch — consistent with mobile-first).
- **Revenue:** $49/mo flat (note: willingness-to-pay is a flagged assumption from the VPC brief).
- **Cost:** SMS gateway fees, hosting, support.
- **Key Metrics:** activated clinics, reminders sent, no-show rate reduction per clinic.
- **Unfair Advantage:** none yet honest — flagged as the canvas's weakest box (a candidate that claims "best UX" here would be dropped).

Riskiest assumption: *solo practitioners will switch from free phone-call reminders to a paid app to cut no-shows.* The MVP (handed to [[mvp-scoping]]) is therefore a concierge test — manually run reminders for 5 clinics for a month and measure no-show reduction and willingness to pay — not a full app build. The Creator hands these candidates to the Reviewer, who scores them with [[lean-canvas-rubric]].
