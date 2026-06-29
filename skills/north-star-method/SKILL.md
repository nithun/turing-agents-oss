---
name: north-star-method
description: >-
  The methodology (theory) for Stage 4 of the product-strategy pipeline: choosing a single North
  Star metric that captures the core value the product delivers to customers, and the input-metric
  tree that drives it. Covers what a North Star is and is not, the value-capture test, the three
  archetypes (attention / engagement / production), leading-vs-lagging, gameability, and how the
  North Star must trace down from the approved Golden Circle / VPC / Lean Canvas+MVP and up into
  the Stage 5 OKRs. Read this whenever you are a north-star-researcher, north-star-creator,
  north-star-reviewer, or north-star-approver and need the underlying theory (the authoring HOW
  lives in north-star-authoring; the scoring lives in north-star-rubric). Trigger words: North
  Star metric, NSM, value metric, leading indicator, input metric tree, one metric that matters,
  product value capture, Sean Ellis / Amplitude North Star framework.
---

# North Star method (Stage 4 theory)

## When to use this

Read this skill when you are any agent in the **Stage 4 (North Star)** quad and need the underlying methodology: the `north-star-researcher` finding candidate metrics, the `north-star-creator` drafting them, or the `north-star-reviewer`/`north-star-approver` judging them. This is the **theory** skill — *what a North Star is and what makes one good*. Its two companions split the rest of the job:

- [[north-star-authoring]] — *how the Creator writes* a North Star candidate (structure, the value rationale, the input tree presentation).
- [[north-star-rubric]] — *how the Reviewer/Approver score* it (the criteria, weights, score bands).

Pair this with [[metric-tree]] (the mechanics of decomposing the metric into inputs), [[evidence-sourcing]] (every causal claim is verified or flagged), and [[product-strategy-foundations]] (where Stage 4 sits in the pipeline). It consumes the approved Golden Circle, the approved VPC, and the approved Lean Canvas + MVP — and it produces the metric that Stage 5 OKRs will move.

## What a North Star metric is (and is not)

A **North Star metric (NSM)** is the *single* metric that best captures the core value your product delivers to its customers. It is the one number that, if it goes up, means customers are getting more of the value you exist to provide — and, as a consequence, the business succeeds. It is a **leading proxy for sustainable business value**, expressed in customer-value terms, not finance terms.

The canonical framing (Sean Ellis; codified in Amplitude's *North Star Playbook*): the NSM sits between your daily work and your long-term lagging outcomes (revenue, retention). It is **leading enough to steer by** yet **value-faithful enough that gaming it is hard**.

It **is**:
- **Singular.** One metric. Stage 4 produces exactly one North Star (handover §5). A "North Star" that is three metrics is a dashboard, not a North Star.
- **A value-capture proxy.** It rises when customers experience the product's core value, and the rise *predicts* durable business results.
- **Leading, not lagging.** You can move it this period and watch the lagging outcomes (revenue, churn) respond later (see [[metric-tree]] for the leading/lagging distinction).
- **Decomposable.** It has a small set of input metrics that causally drive it — the input tree.

It is **not**:
- **Revenue, ARR, or any pure business-outcome metric.** Those are lagging *results* the North Star predicts, not the North Star itself. (Revenue measures value *captured by the business*; the NSM measures value *delivered to the customer*. They correlate, but optimizing revenue directly invites value-destroying tactics.)
- **A vanity activity count.** "Total signups", "pageviews", "downloads" count activity that may carry no value. The NSM must reflect value *experienced*, not motion.
- **An internal output.** "Features shipped", "tickets closed" — output, not customer value.
- **A constellation.** Some teams keep secondary "guardrail" metrics around the NSM; that is fine, but the *North Star itself* is one metric (handover §5).

## The value-capture test (the heart of the method)

A candidate North Star passes the value-capture test when **a single unit increase in the metric means a customer just got more of the core value the product exists to deliver** — the same value named in the approved Golden Circle's *Why* and delivered by the approved VPC's pain relievers / gain creators.

Ask, for any candidate:
1. **Does moving it up mean a customer got real value?** If the metric can rise while customers get *nothing* (or less), it fails — it is measuring motion, not value.
2. **Is that value the one we exist to deliver?** Trace it to the Golden Circle *Why* and the VPC gains. A metric that captures *some* value but not *our* value is a misaligned North Star (the Approver will fail it on alignment).
3. **Does its rise predict durable business success?** Customers getting more value should, over time, show up as retention/revenue. If there is no plausible path from the metric to the business, it is a feel-good number.

Only metrics that pass all three are real candidates.

## The three North Star archetypes

Most strong North Stars fall into one of three families (Amplitude's framing). Use them to generate and to sanity-check candidates:

| Archetype | Captures value via… | Examples | Best when |
|---|---|---|---|
| **Attention** | Time/sessions of valuable use | "weekly time spent in [valuable activity]" | Media, content, consumer entertainment — value *is* engaged time |
| **Engagement** | Frequency/breadth of value-moments | "weekly active teams completing [core action]", "messages sent per active user" | SaaS, marketplaces, social — value accrues per meaningful action |
| **Production** | Volume of valuable output created/transacted | "confirmed appointments kept per clinic/week", "nights booked", "rides completed" | Tools, marketplaces, transactional products — value is a completed unit of work |

A product can plausibly sit in more than one; the Creator should explore candidates across archetypes (this is a natural divergence axis for [[candidate-generation]]). The archetype is a *generator*, not a constraint — the value-capture test, not the family, decides.

## Leading vs lagging, and the input tree

The North Star is itself a *leading* value metric, and it sits at the **root of an input-metric (driver) tree** — the few leading metrics that causally roll up to it. Building that tree is governed by [[metric-tree]]; the essentials Stage 4 needs:

- The North Star is the **single root**.
- Its **3–5 first-level inputs** are *leading* drivers (breadth × depth × frequency × quality, or a funnel), each one a distinct lever a team can pull this period.
- The **roll-up relationship must be stated** (sum / product / funnel) — if you cannot say how the inputs produce the root, the tree is decoration.
- Every causal link ("input X drives the North Star") is a claim → verified with data or flagged as an assumption per [[evidence-sourcing]].

The input tree is not optional: Stage 4's `APPROVED.md` is "North Star metric **+ its input-metric tree**" (handover §5). The tree is what makes the North Star *operable* — and it is what Stage 5's OKR key results will target (every KR should trace to a node in this tree).

## Gameability — the failure mode to design against

A North Star is **gameable** if a team can make the number go up *without customers getting more value*. Gameability is the single most dangerous defect in an NSM because the whole org optimizes toward it. The Reviewer scores gameability explicitly (see [[north-star-rubric]]). Design against it:

- Prefer **value-completion** metrics ("appointments *kept*", "orders *delivered*") over **value-attempt** metrics ("appointments *booked*", "notifications *sent*") — the closer the metric sits to realized value, the harder it is to game.
- Avoid metrics a team can pump with volume tactics (spammed notifications, forced clicks, dark patterns).
- For each candidate, write the **"how would a cynical team game this?"** note. If gaming it is easy and value-free, redesign the metric.

## Alignment — flows down from upstream, up into OKRs

Per handover principle 5 ("alignment flows downhill"), a Stage 4 North Star must cohere with **every** approved upstream artifact:

- **Golden Circle (*Why*)** — the value the NSM captures must be the value the org says it exists to deliver.
- **VPC (gains / pain relievers)** — the NSM should rise when the canvas's pain relievers and gain creators are working.
- **Lean Canvas + MVP** — the NSM should be the thing the MVP is built to move; if the MVP can't plausibly influence the NSM, one of them is wrong.

And it must be **operable downstream**: its input tree gives Stage 5 the leading metrics that OKR key results will target. A North Star with no actionable inputs cannot anchor OKRs.

## Non-negotiable rules

- **Exactly one North Star metric.** Stage 4 produces a single NSM, not a set. *(Source: handover §5 — "North Star metric + its input-metric tree".)*
- **The North Star captures delivered customer value, never pure business outcome.** Revenue/ARR are lagging results it predicts, not the metric itself. *(Source: handover §6 Stage 4 row — "capture delivered customer value"; this skill's value-capture test.)*
- **The North Star is leading; build its input tree from leading metrics.** *(Source: handover §6 Stage 4 rubric — "leading-vs-lagging quality"; [[metric-tree]].)*
- **Ship the input-metric tree with the metric.** The metric alone is not the Stage 4 artifact. *(Source: handover §5.)*
- **Design against gameability and write the gaming note.** *(Source: handover §6 Stage 4 rubric — "gameability".)*
- **Trace the North Star to every approved upstream artifact and to its downstream inputs.** *(Source: handover §3 principle 5; §6 Stage 4 rubric — "alignment".)*
- **Source or flag every causal claim in the tree.** *(Source: [[evidence-sourcing]] / project lesson L-008.)*

## Anti-patterns

- **Revenue-as-North-Star.** "Grow ARR" — lagging, business-outcome, invites value-destroying tactics. Use the value metric ARR *predicts*.
- **Vanity North Star.** "Total registered users" — rises forever, including from churned and inactive users; measures motion, not value.
- **The metric constellation.** Picking three "North Stars"; the org then optimizes none of them. Choose one (keep the others as guardrails if needed).
- **A gameable attempt-metric.** "Appointments booked" instead of "appointments kept" — a clinic can book ghosts; value isn't delivered until the appointment is kept.
- **A North Star with no input tree.** A pretty metric nobody can act on this quarter. The tree is what makes it operable.
- **Upstream-blind metric.** A clever NSM that captures value the Golden Circle never claimed — disqualified on alignment regardless of how good the metric is.

## Worked example (run `acme`)

Upstream (approved): Golden Circle *Why* = "we believe clinics should never lose a patient to a missed appointment"; VPC gain = "a full, kept schedule with low no-shows"; MVP = automated patient reminders + confirmation.

- **Weak candidate (rejected):** *"Monthly recurring revenue."* Lagging, business-outcome, gameable via pricing tricks — fails the value-capture test (revenue can rise while clinics still lose patients).
- **Weak candidate (rejected):** *"Reminders sent per week."* Pure activity; a clinic could spam patients and the number soars while value drops. Gameable, not value-tied.
- **Strong candidate (production archetype):** *"Confirmed appointments **kept** per clinic per week."* Passes the value-capture test — a unit increase means a clinic ran its schedule and a patient was seen (the exact value the Why claims). Leading relative to revenue. Hard to game (you can't fake a *kept* appointment cheaply). Decomposes (per [[metric-tree]]) into active clinics × appts booked/clinic × confirmation rate × show rate — four leading inputs Stage 5 OKRs can target.

The Creator carries this candidate (and 2–4 alternatives across archetypes) into [[north-star-authoring]]; the Reviewer scores them with [[north-star-rubric]].
