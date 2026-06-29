---
name: evidence-sourcing
description: >-
  Evidence standard for every researcher in the product-strategy squad. Defines what
  counts as evidence, a uniform citation format, and the non-negotiable rule that every
  claim is explicitly tagged as a VERIFIED fact (with a source) or a flagged ASSUMPTION
  (never silently asserted). Mirrors the project's verify-or-flag lesson (L-008). Read it
  whenever you are a golden-circle / vpc / lean-canvas / north-star / okr researcher
  assembling a research brief, or any agent that asserts a factual claim about the org,
  market, customers, or competitors. Trigger words: evidence, citation, source, verify,
  assumption vs fact, flag unverified, research credibility, where did this claim come from.
---

# Evidence sourcing (verify-or-flag)

## When to use this

Use this skill any time you put a factual claim into a research brief, a candidate artifact, or a review — anything of the form "the market is X", "this competitor does Y", "customers want Z", "the org's revenue is N". It is the credibility contract for the whole squad: downstream Creators, Reviewers, and Approvers trust the brief only because every claim in it is either sourced or honestly flagged. Use it with `org-context-research` (which tells you *where* to source) — this skill governs *how you record and qualify* whatever you find.

Do not use it to decide methodology or scoring — that is the per-stage domain skills.

## The core principle: verify or flag, never silently assert

Every factual claim has exactly one of two statuses:

- **VERIFIED** — backed by a real, citable source you actually consulted. It carries a citation.
- **ASSUMPTION** — a reasonable inference, a placeholder, or a belief you could not confirm. It is **explicitly labeled** as an assumption and routed to the brief's open-questions list.

There is no third category. An unlabeled claim that is really a guess is the failure this skill exists to prevent — it propagates downstream as if it were fact, and a strategy built on a hidden guess fails silently. This mirrors **L-008** (verify the artifact / claim before treating it as done; unverified work is technical debt that compounds silently) applied to research output rather than built capabilities.

## Evidence tiers (use the strongest you have; record which it is)

| Tier | What it is | Examples | Treat as |
|---|---|---|---|
| A — Primary org | First-party org material you read directly | mission doc, board deck, financials, the founder's own words, internal metrics | VERIFIED (strongest) |
| B — Primary external | First-party external material | a competitor's own pricing page, a customer interview transcript, a published filing | VERIFIED |
| C — Reputable secondary | Credible third-party reporting | industry analyst report, reputable news, a dated market-size study | VERIFIED (note recency) |
| D — Weak / anecdotal | Single data point, undated, unattributed, or low-credibility | a forum comment, "I've heard", an old blog post | ASSUMPTION unless corroborated |
| E — Inference | Your own reasoning with no external source | "they probably target SMBs because…" | ASSUMPTION (always) |

A claim is VERIFIED only at tiers A–C with a citation. Tiers D–E are ASSUMPTIONS and go to open questions.

## Citation format (uniform across the squad)

Write every verified claim inline with a bracketed citation, and keep a `## Sources` list at the foot of the brief keyed by a short id:

```
The clinic-scheduling market grew ~12% YoY in 2025. [S3]
Acme's stated mission is "enterprise-grade scheduling for small clinics". [S1]
```

```
## Sources
- [S1] Acme mission page — internal /docs/mission.md (org primary, tier A) — read 2026-06-22
- [S3] HealthTech Market Report 2025, GroveAnalytics, p.14 (secondary, tier C) — read 2026-06-22
```

Each source entry carries: **id**, **what it is**, **tier (A–E)**, and **date consulted/published**. For a URL, include it; for an internal file, include the path; for an interview, include who and when. A citation with no locatable origin is not a citation — downgrade the claim to an assumption.

Flag assumptions inline too, and collect them:

```
Their primary segment is solo practitioners. [ASSUMPTION — inferred from pricing tiers, tier E; not confirmed]
```

```
## Open questions / assumptions to verify
- Is "solo practitioners" actually Acme's primary segment, or just the cheapest tier? [blocks: VPC segment choice]
```

## Procedure

1. **State the claim.** Write what you want to assert.
2. **Find the strongest available source.** Prefer tier A → E in that order. Actually open it; do not cite from memory of having seen something.
3. **Classify.** Tier A–C with a real source → VERIFIED. Tier D–E, or no locatable source → ASSUMPTION.
4. **Tag inline.** VERIFIED claims get `[Sx]`; ASSUMPTIONS get `[ASSUMPTION — why, tier]`.
5. **Register it.** Add VERIFIED sources to `## Sources`; add ASSUMPTIONS to `## Open questions / assumptions to verify`, noting what downstream decision each one blocks.
6. **Never upgrade by wishful thinking.** An assumption becomes verified only when a real source is found — not because it "feels right" or "everyone knows it."
7. **Surface conflicts.** If two sources disagree, record both and flag the conflict as an open question rather than picking one silently (consistent with the framework's surface-the-conflict rule, L-006).

## Non-negotiable rules

- **Every factual claim is tagged VERIFIED or ASSUMPTION — no silent assertions.** This is the verify-or-flag contract. *(Source: project lesson L-008 — unverified work is technical debt that compounds silently; applied to research claims.)*
- **A VERIFIED claim carries a locatable citation (id, what, tier, date).** No origin → it is an assumption, not a fact. *(Source: this skill; mirrors L-008's "run or test it in the same session" — verify before treating as done.)*
- **Assumptions go to the brief's open-questions list, annotated with the downstream decision they block.** A buried assumption is the thing this skill prevents. *(Source: handover §4.1 — the research brief carries "evidence + open questions".)*
- **Prefer the strongest available evidence tier; record the tier you used.** Tier-D anecdote dressed as fact is a downgrade waiting to be caught. *(Source: this skill's tier table.)*
- **Surface source conflicts; never resolve them silently.** Two disagreeing sources → both recorded, conflict flagged. *(Source: framework lesson L-006 — surface conflicts before acting.)*

## Anti-patterns

- **Naked assertions.** "The market is growing fast" with no tag and no source — the reader cannot tell fact from hope. Tag it.
- **Citation theater.** A `[S2]` that points to nothing locatable, or "industry reports say" with no named report. A fake citation is worse than an honest assumption.
- **Laundering an inference into a fact.** Reasoning your way to "they target SMBs" and then writing it unqualified. Inference is always tier E → ASSUMPTION.
- **Hiding the assumption count.** A brief with zero open questions on a real org is almost always under-flagging, not omniscient. Honest research surfaces what it could not confirm.
- **Citing stale data without a date.** A 2019 market-size figure presented as current. Always carry the date; recency is part of credibility.

## Worked example — a Stage 2 (VPC) research claim

The `vpc-researcher` is assembling the customer profile for run `acme` and wants to assert the segment's top pain.

Draft claim: *"Solo-practitioner clinics lose significant revenue to patient no-shows."*

- **Source hunt:** found two interview transcripts (tier B) where clinic owners cite no-shows as their #1 cost, and one analyst note (tier C) putting no-show revenue loss at 8–12% for small practices.
- **Classify:** tier B + C with locatable sources → VERIFIED.
- **Write it:**

  ```
  Solo-practitioner clinics rank patient no-shows as their top revenue leak,
  estimated at 8–12% of practice revenue. [S5][S6]
  ```
  ```
  ## Sources
  - [S5] Clinic-owner interviews (n=2), run acme, 2026-06-19 (external primary, tier B)
  - [S6] "Small-Practice Economics 2025", GroveAnalytics, p.7 (secondary, tier C) — read 2026-06-22
  ```

A second, unconfirmed claim — *"they would pay $50/mo for reminders"* — has no source (tier E). It is **not** written into the profile as fact; it goes to open questions:

```
## Open questions / assumptions to verify
- Willingness-to-pay for automated reminders (~$50/mo?) is unconfirmed. [blocks: Lean Canvas revenue block, Stage 3]
```

The `vpc-creator` downstream now knows exactly which inputs are solid (no-show pain) and which are open bets (pricing), so it does not build a candidate that silently depends on an unverified number. The `vpc-reviewer` can score evidence quality directly off these tags.
