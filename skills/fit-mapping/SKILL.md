---
name: fit-mapping
description: >-
  How to demonstrate FIT between the Value Map and the Customer Profile in a Stage 2 Value
  Proposition Canvas — mapping each pain reliever onto a ranked pain and each gain creator onto
  a ranked gain, identifying the three levels of fit (problem-solution, product-market,
  business-model), and exposing unaddressed top-ranked items. Use when you are the vpc-creator
  proving a candidate's fit, or the vpc-reviewer checking it. Pair with vpc-authoring (which
  builds the Value Map) and jobs-pains-gains (which ranks the profile items fit is judged against).
  Trigger words: value proposition fit, problem-solution fit, product-market fit, does the value
  prop fit the customer, map relievers to pains, fit assessment, VPC fit, the two sides match.
---

# Fit mapping (proving the two sides of the VPC match)

Fit is the **point** of the Value Proposition Canvas. A complete Value Map ([[vpc-authoring]]) and an accurate Customer Profile ([[customer-profiling]] + [[jobs-pains-gains]]) are worthless if they don't *connect*. This skill is the method for demonstrating — explicitly, item by item — that the offer's pain relievers and gain creators address the customer's **top-ranked** pains and gains. It is used by the `vpc-creator` to *show* fit and by the `vpc-reviewer` to *score* it ([[vpc-rubric]] `fit_quality`).

## When to use this

Use it when you are the `vpc-creator` assembling the `## Fit` section of a candidate, or the `vpc-reviewer` evaluating it. You need both sides of one candidate: the ranked jobs/pains/gains shortlist (from [[jobs-pains-gains]]) and the Value Map's relievers/creators (from [[vpc-authoring]]). Load [[product-strategy-foundations]] for orientation.

## The three levels of fit (Osterwalder)

Fit is achieved progressively. Name which level a candidate *claims* — and don't over-claim:

1. **Problem-solution fit** — *on paper*: you have evidence customers have the jobs/pains/gains you target, and your Value Map addresses the important ones. **This is the level Stage 2 can legitimately claim.** It's a designed hypothesis, not proof.
2. **Product-market fit** — *in the market*: customers actually want and use your value proposition; the relievers/creators get traction. Established in Stage 3+ (Lean Canvas / MVP) — Stage 2 may *aim* at it but cannot *claim* it.
3. **Business-model fit** — *at scale*: the value proposition is embedded in a profitable, scalable model. A Stage 3+ concern (Lean Canvas).

A Stage 2 VPC that claims "product-market fit" is over-claiming — flag it. Stage 2's job is a strong, evidence-grounded **problem-solution fit hypothesis** that Stage 3's MVP will test.

## The mapping procedure (mechanical)

```
1. List the profile's TOP-ranked items: top 3-5 pains (by severity × frequency) and top 3-5 gains
   (by relevance), plus the critical job(s) they sit around. This is the fit target.
2. For each PAIN RELIEVER in the Value Map: name the exact ranked pain it relieves and HOW MUCH
   (kills it / substantially reduces / marginally eases). A reliever that maps to no ranked pain is
   a free-floating feature → flag it.
3. For each GAIN CREATOR: name the exact ranked gain it creates and how strongly
   (delivers a required gain / produces a desired-or-unexpected gain). Unmapped creator → flag.
4. Build the coverage table — rows = top-ranked pains & gains, columns = which reliever/creator covers each.
5. Find the GAPS: any TOP-ranked pain or gain with no reliever/creator. Each gap is either
   (a) deliberate (out of MVP scope — state why) or (b) a real fit hole (the candidate under-fits).
6. Find the WASTE: any reliever/creator that maps only to a trivial/low-ranked item, or to nothing.
   Waste is a signal the offer is solving for the wrong things.
7. Name the FIT LEVEL claimed (problem-solution for Stage 2) and the evidence behind it.
8. Write the fit assessment into the candidate's ## Fit section (Creator) or the review (Reviewer).
```

## What "good fit" looks like

- **Every top-ranked, severe/frequent pain has a reliever**, and the strongest relievers point at the most severe pains (not the easy ones).
- **The required and expected gains are all created**, plus at least one desired/unexpected gain creator that differentiates.
- **No important pain or gain is silently unaddressed** — gaps are deliberate and stated, or they're fit holes the Reviewer will catch.
- **Little waste** — few relievers/creators that address nothing ranked.
- **The fit level is honestly named** — problem-solution at Stage 2, not an over-claim of product-market.

## Non-negotiable rules

- **Fit is judged against the RANKED top items, not the full list.** Relieving three trivial pains while the extreme/daily one goes unaddressed is *not* fit. *(Source: [[jobs-pains-gains]] ranking; Osterwalder, address the pains/gains that matter most.)*
- **Every reliever maps to a named pain; every creator maps to a named gain.** Unmapped elements are flagged as waste, not counted as fit. *(Source: Osterwalder, the Value Map mirrors the profile; [[vpc-authoring]] checklist [C].)*
- **Gaps are stated, never hidden.** A top-ranked item with no coverage is either a declared out-of-scope decision or a fit hole — say which. *(Source: [[vpc-rubric]] `fit_quality`; handover §3 principle 3, confidence is explicit.)*
- **Claim only problem-solution fit at Stage 2.** Product-market and business-model fit are Stage 3+ — over-claiming is a defect. *(Source: Osterwalder's three levels of fit; [[product-strategy-foundations]] pipeline order.)*
- **Fit must stay inside the Golden Circle.** A fit achieved by drifting outside the approved Why/How is not valid fit — it's downstream drift. *(Source: handover §3 principle 5; [[product-strategy-foundations]].)*

## Anti-patterns

- **Relieving the easy pains.** Coverage of three minor pains looks like fit on a count, but leaves the severe/frequent pain — the one that drives the buy — unaddressed.
- **Counting features as fit.** A long products & services list with no mapping to pains/gains is the opposite of fit; it's an offer in search of a customer.
- **Hiding the gaps.** Omitting the unaddressed top pain so the candidate looks complete. The Reviewer reconstructs the coverage table and finds it anyway.
- **Over-claiming the fit level.** Calling a paper hypothesis "product-market fit." Stage 2 earns problem-solution fit only.
- **Symmetric padding.** Inventing a gain creator to mirror every pain reliever 1:1 even when no ranked gain calls for it — that's waste dressed as coverage.

## Worked example

Run `acme`, candidate 1 (from the [[vpc-authoring]] example). Top-ranked target: pains = no-shows (extreme/daily), double-booking (high/weekly); gains = mobile schedule (required), no-show prediction (desired); critical job = "fill the day without no-shows."

Coverage table:

| Top profile item (rank) | Covered by | Strength |
|---|---|---|
| Pain: no-shows (extreme/daily) | SMS reminders + waitlist auto-fill | kills/substantially reduces [src: pilot −30%] |
| Pain: double-booking (high/weekly) | one-tap conflict check | substantially reduces |
| Gain: mobile schedule (required) | today's schedule on phone | delivers |
| Gain: no-show prediction (desired) | risk score per appointment | produces [ASSUMPTION — model unbuilt] |

- **Gaps:** social "look modern" job — *deliberately* out of MVP scope (lower rank), stated.
- **Waste:** none — every reliever/creator maps to a top item.
- **Fit level claimed:** problem-solution fit. Evidence: discovery interviews + a pilot showing the no-show reliever works; the prediction creator is the riskiest assumption (→ Stage 3 MVP test). Does **not** claim product-market fit.

Result: a candidate whose two sides demonstrably connect on the items that matter, with the one gap declared and the one assumption flagged — exactly what [[vpc-rubric]] `fit_quality` rewards.
