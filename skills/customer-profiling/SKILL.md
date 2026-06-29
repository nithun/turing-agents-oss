---
name: customer-profiling
description: >-
  How to identify, segment, and characterize the customer segments for Stage 2 of the
  product-strategy pipeline (Osterwalder Customer Profile / Value Proposition Canvas).
  Covers choosing the unit of analysis (segment, not "everyone"), splitting a market into
  distinct segments, picking the primary segment for MVP, and writing a one-segment-per-profile
  brief that the jobs-pains-gains skill then fills in. Use when you are the vpc-researcher
  gathering and structuring customer segments from the approved Golden Circle, or any Stage 2
  agent that needs to know which customer the profile is about and why. Trigger words:
  customer segment, target customer, who is the customer, segmentation, primary segment,
  customer profile, persona, ideal customer, jobs to be done audience, VPC right side.
---

# Customer profiling (choosing and characterizing the segment)

This is the Stage 2 method skill for the **right side** of the Value Proposition Canvas — the *customer*. Before anyone can name a customer's jobs, pains, and gains (see [[jobs-pains-gains]]), you must decide **whose** jobs, pains, and gains. This skill is about getting the unit of analysis right: a Customer Profile is always about **one specific segment**, never "the market" and never "everyone." Pick the wrong segment and every downstream artifact (VPC fit, Lean Canvas problem block, North Star, OKR) inherits the error.

## When to use this

Use it when you are the `vpc-researcher` (or any Stage 2 agent) and have:
- the approved `artifacts/<run>/golden-circle/APPROVED.md` (your binding upstream constraint), and
- any internal org signal (existing customers, sales notes, support tickets) plus external market signal.

Load [[product-strategy-foundations]] first for orientation, then this skill to define the segments, then [[jobs-pains-gains]] to characterize each one. Your output is the customer half of `artifacts/<run>/vpc/research-brief.md` — **one Customer Profile section per segment**, with the primary segment flagged.

## The core methodology (Osterwalder, *Value Proposition Design*)

The Value Proposition Canvas has two sides that must **fit**: the **Customer Profile** (right, circle) describes a segment; the **Value Map** (left, square) describes your offer. This skill builds the right side. Osterwalder's non-negotiable rule: **profile one segment at a time.** Different segments have different jobs/pains/gains, so a profile that blends segments produces a value proposition that fits none of them.

A segment is a group of customers who share **the same jobs, the same top pains, and the same desired gains** — i.e. you could serve them all with one value proposition. If two groups would need materially different value propositions, they are two segments, not one.

## Procedure (mechanical)

```
1. Read the approved Golden Circle. Extract the implied customer: the Why names a belief held FOR someone;
   the What names an offering bought BY someone. Write one line: "GC implies a customer who …".
2. Enumerate candidate segments from internal + external signal:
   - internal: who already buys / uses / asks (existing customers, sales pipeline, support tickets, churn notes)
   - external: who the market/competitors target; adjacent under-served groups
   List 3-7 candidate segments; name each by role + context, not demographics alone
   (e.g. "solo-practitioner clinics drowning in no-shows", not "small businesses").
3. De-duplicate / split: merge segments that would buy the SAME value proposition; split any segment
   whose sub-groups have materially different top jobs/pains/gains. The test is always "same value prop?".
4. Score each segment on a 3-factor screen (record the scores in the brief):
   - Pain intensity: how acute/frequent is their top unmet need?
   - Reachability: can the org actually reach and serve them (channel, GTM)?
   - Strategic fit: does serving them advance the Golden Circle Why? (a segment the Why doesn't serve is out)
5. Pick the PRIMARY segment = highest combined pain × reachability × fit. Flag it explicitly.
   Per handover §10, Stage 2 builds for the primary segment in MVP; queue the rest as follow-on Backlog tasks.
6. For each segment write a profile stub the jobs-pains-gains skill will fill:
   name, one-line description, why it's a distinct segment, the 3-factor scores, and (for non-primary)
   a note that it's queued not built.
7. Hand off to jobs-pains-gains to populate jobs/pains/gains per segment, evidence-sourced.
```

## Non-negotiable rules

- **One segment per profile — never blend.** A profile that mixes segments fits none of them. *(Source: Osterwalder, profile one segment at a time; handover §5 Stage 2 row "Customer Profile(s)".)*
- **The segment must serve the Golden Circle Why.** A segment the approved Why does not exist to serve is out of scope, however attractive — alignment flows downhill. *(Source: handover §3 principle 5; [[product-strategy-foundations]].)*
- **Pick exactly one primary segment for MVP**; queue the others as follow-on Backlog tasks rather than building parallel VPCs now. *(Source: handover §10 "Customer segments in Stage 2 … Recommend: primary segment for MVP, others queued.")*
- **Name segments by job + context, not demographics alone.** "Small businesses" is not a segment; "owner-operators who lose revenue to no-shows" is. A segment is defined by what its members are trying to get done.
- **Every segment claim is evidence-sourced or flagged as an assumption.** Use [[evidence-sourcing]]; a profile built on un-flagged guesses fails the [[vpc-rubric]] `evidence` criterion.
- **Distinctness must be justified.** State, per segment, *why* it is not the same as the others (different top job/pain). If you can't, merge them.

## Anti-patterns

- **"Everyone is our customer."** The fastest way to a value proposition that fits no one. Force a primary segment.
- **Demographic-only segments.** Age/size/industry alone don't predict jobs-pains-gains; segment by what they're trying to accomplish.
- **Inventing a segment the Golden Circle doesn't serve** because it looks lucrative. That's an uphill contradiction — re-open Stage 1 or escalate, don't smuggle it in.
- **Splitting into too many micro-segments.** If two groups would buy the same value proposition, they're one segment. Over-splitting fragments the MVP.
- **Skipping the primary flag.** Downstream stages need to know which single segment the VPC, Lean Canvas, and North Star are built for.

## Worked example

Run `acme`. Approved Golden Circle Why: *"We believe small clinics deserve enterprise-grade scheduling."* How: *"radically simple, mobile-first."*

1. GC implies a customer who: *runs a small clinic and is underserved by complex enterprise scheduling tools.*
2. Candidate segments (internal pipeline + external): (a) solo-practitioner clinics, (b) 5–15 provider group practices, (c) hospital outpatient departments, (d) dental offices, (e) veterinary clinics.
3. De-dup/split: (c) hospital outpatient is a different value prop (procurement, integration) → out of segment family; (a) and (b) share jobs but differ on the *admin-staff* job (solo has none) → split.
4. 3-factor screen: solo-practitioner clinics — pain 9 (owner does scheduling themselves, no-shows hit personally), reach 8 (mobile-first reaches them, low-friction GTM), fit 9 (squarely the Why). Group practices — pain 7, reach 7, fit 8. Dental — pain 6, reach 5, fit 6.
5. **Primary = solo-practitioner clinics** (9×8×9). Group practices and dental queued as follow-on Backlog tasks.
6. Profile stub for the primary: "Solo-practitioner clinics — single owner-clinician who personally manages scheduling; distinct because they have no admin staff to absorb scheduling friction (the group-practice segment does). Scores 9/8/9. PRIMARY — build now."
7. Hand to [[jobs-pains-gains]] to populate the primary segment's jobs/pains/gains with evidence.

Result: a single, evidence-screened primary segment, named by what it's trying to get done, traceable up to the Golden Circle — ready for the jobs/pains/gains pass.
