---
name: jobs-pains-gains
description: >-
  The Customer Profile theory for Stage 2 of the product-strategy pipeline — how to enumerate
  a segment's customer JOBS (functional, social, emotional, supporting), PAINS (undesired
  outcomes, obstacles, risks), and GAINS (required, expected, desired, unexpected), then rank
  them by importance/severity so the Value Map can target the ones that matter. Use when you
  are the vpc-researcher characterizing a chosen segment (after customer-profiling has picked it),
  or any Stage 2 agent that needs the precise definition of a job vs a pain vs a gain and how to
  prioritize them. Trigger words: jobs to be done, customer jobs, pains, gains, pain points,
  gain creators, customer profile circle, JTBD, what does the customer need, prioritize pains.
---

# Jobs, Pains, Gains (the Customer Profile, right side of the VPC)

This is the Stage 2 theory skill for the **content** of the Customer Profile. After [[customer-profiling]] has chosen and named the segment, this skill fills the profile circle with the three things the Value Map must later address: the customer's **jobs**, **pains**, and **gains** — ranked by how much they matter. Get these precise and prioritized, and the value proposition has a target. Get them vague or unranked, and the VPC ([[vpc-authoring]]) maps relievers onto pains no one actually feels.

## When to use this

Use it when you are the `vpc-researcher` and have a chosen segment (from [[customer-profiling]]) plus internal/external evidence. Load [[product-strategy-foundations]] for orientation. Your output is the jobs/pains/gains content of each Customer Profile section in `artifacts/<run>/vpc/research-brief.md`, every item evidence-sourced via [[evidence-sourcing]]. The downstream [[fit-mapping]] skill maps the Value Map onto exactly these items, and [[vpc-rubric]] scores how accurately you captured them (`profile_accuracy`).

## The three elements (Osterwalder, *Value Proposition Design*)

Always written **from the customer's point of view** — what *they* are trying to do and feel, never what you wish they wanted.

### Customer Jobs — what the segment is trying to get done

The tasks customers are trying to complete, problems they're solving, needs they're satisfying. Four types:

- **Functional jobs** — a concrete task ("schedule a patient", "reduce no-shows"). Usually the most visible.
- **Social jobs** — how they want to be perceived ("look professional and modern to patients").
- **Emotional jobs** — how they want to feel ("feel in control of my day", "stop dreading Monday's schedule").
- **Supporting jobs** — buying, co-creating, transferring value (evaluating tools, onboarding staff).

Rank jobs by **importance** to the customer (critical → trivial). A profile lists the *significant* jobs, not every conceivable task.

### Customer Pains — bad outcomes, obstacles, and risks around the jobs

Anything that annoys customers before, during, or after getting a job done, or that prevents them from getting it done. Three kinds:

- **Undesired outcomes/problems** — functional ("the tool double-books"), social ("staff looks disorganized"), emotional ("constant anxiety about gaps").
- **Obstacles** — what stops them starting or finishing a job ("no time to learn complex software").
- **Risks** — what could go wrong ("a missed appointment loses a day's revenue").

Rank pains by **severity** (extreme → moderate). Pair severity with **frequency** in a note — a moderate pain felt daily can outweigh a severe one felt yearly.

### Customer Gains — outcomes and benefits the segment wants

The positive outcomes customers want, including ones they wouldn't expect. Four types:

- **Required gains** — without these the solution wouldn't work ("it must show today's schedule").
- **Expected gains** — basic expectations ("syncs across my phone and front desk").
- **Desired gains** — would love but don't expect ("predicts likely no-shows").
- **Unexpected gains** — beyond expectations; the delighters ("automatically fills cancellations from a waitlist").

Rank gains by **relevance** (essential → nice-to-have).

## Procedure (mechanical)

```
1. Confirm the segment from customer-profiling (one segment per profile — never blend).
2. JOBS: list the significant functional, social, emotional, and supporting jobs. Label each type.
   Rank by importance (critical/important/trivial). Phrase from the customer's POV, in their words.
3. PAINS: for each top job, list undesired outcomes, obstacles, and risks. Label the kind.
   Rank by severity AND note frequency. The "extreme + frequent" pains are the targets.
4. GAINS: list required, expected, desired, unexpected gains. Rank by relevance.
   Distinguish "must work" (required/expected) from "would delight" (desired/unexpected).
5. EVIDENCE: tag every item with a source (interview, ticket, market data) or flag it [ASSUMPTION].
   Unsupported items are explicitly marked, not silently asserted (see evidence-sourcing).
6. PRIORITIZE the profile: pull out the top 3-5 jobs, top 3-5 pains, top 3-5 gains — the "ranked shortlist".
   This shortlist is what the Value Map must target; fit is judged against it (fit-mapping, vpc-rubric).
7. Write into research-brief.md under the segment, ready for the Creator to build the Value Map against.
```

## Non-negotiable rules

- **Customer's point of view only.** Jobs/pains/gains are about what the customer is trying to do and feel — never your features or wishes. A "pain" phrased as "they don't use our product" is a feature gap, not a customer pain. *(Source: Osterwalder, profile written from the customer's perspective.)*
- **Rank everything.** Jobs by importance, pains by severity (+ frequency), gains by relevance. An unranked profile can't be targeted — the Value Map can't tell which items matter. *(Source: Osterwalder, prioritization is core to the profile; feeds [[fit-mapping]].)*
- **Pains are not negated gains, and gains are not negated pains.** "Slow tool" (pain) and "fast tool" (gain) are different framings — list both only if the customer genuinely articulates both; don't pad by mirroring.
- **One segment only.** If two groups have different top jobs/pains/gains, that's two profiles — go back to [[customer-profiling]]. *(Source: handover §5 Stage 2.)*
- **Evidence or [ASSUMPTION] on every item.** Profile accuracy is scored on whether items are real and sourced. *(Source: [[evidence-sourcing]]; [[vpc-rubric]] `profile_accuracy` and `evidence` criteria.)*
- **Stay inside the Golden Circle.** The jobs/pains/gains you emphasize must be ones the approved Why exists to address — alignment flows downhill. *(Source: [[product-strategy-foundations]]; handover §3 principle 5.)*

## Anti-patterns

- **Feature-shaped pains.** "They don't have our dashboard" describes your product, not their pain. Reframe as the underlying problem ("they can't see today's gaps at a glance").
- **Flat lists.** Twenty unranked pains tell the Creator nothing. The top 3–5 by severity×frequency are the signal.
- **Confusing jobs with solutions.** "Use scheduling software" is a solution; the job is "fill the day's appointments without no-shows." Jobs are solution-agnostic.
- **Only functional jobs.** Social and emotional jobs are often where differentiation lives ("feel in control" can matter more than any feature).
- **Asserting jobs/pains/gains with no source.** An un-flagged guess looks like evidence and corrupts the fit judgment downstream.

## Worked example

Segment (from [[customer-profiling]]): solo-practitioner clinics. Bound by GC Why *"small clinics deserve enterprise-grade scheduling"*, How *"radically simple, mobile-first."*

- **Jobs (ranked):** 1) Functional, *critical*: fill the day's appointments and minimize empty slots [src: 12 discovery interviews]. 2) Emotional, *important*: feel in control of the schedule without a back-office [src: interviews]. 3) Social, *important*: look organized and modern to patients [ASSUMPTION — test]. 4) Supporting: evaluate and adopt a tool in <1 hour [src: churn notes — long setup = #1 churn reason].
- **Pains (ranked by severity × frequency):** 1) *Extreme, daily*: no-shows directly lose a day's revenue (owner eats the cost) [src: support tickets]. 2) *High, weekly*: double-bookings from juggling phone + paper [src: interviews]. 3) *Moderate, at adoption*: existing tools are too complex to set up alone [src: churn notes].
- **Gains (ranked):** Required: see today's schedule on a phone [src: interviews]. Expected: sync front desk ↔ owner's phone. Desired: predict likely no-shows. Unexpected (delighter): auto-fill cancellations from a waitlist [ASSUMPTION — would delight, untested].
- **Ranked shortlist handed to the Creator:** target job = "fill the day without no-shows"; target pains = no-shows (extreme/daily) + double-booking; target gains = mobile schedule (required) + no-show prediction (desired). [[fit-mapping]] will check the Value Map relieves *these* pains and creates *these* gains.

Result: a prioritized, evidence-tagged Customer Profile, written in the customer's voice and inside the Golden Circle — a concrete target for the Value Map.
