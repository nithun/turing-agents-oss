---
name: org-context-research
description: >-
  How a product-strategy researcher sources the context the Creator needs and structures it
  into a research brief. Covers sourcing INTERNAL context (org mission, goals, strategy docs,
  internal metrics, stakeholder intent) and EXTERNAL context (market size and trend, customers,
  competitors, category beliefs), then assembling artifacts/<stage>/research-brief.md as
  evidence + open questions. Used by the Stage 1–3 researchers (golden-circle-researcher,
  vpc-researcher, lean-canvas-researcher). Read it whenever you must gather and structure
  context before any artifact is authored. Trigger words: research brief, source org context,
  market research, competitor research, customer research, internal vs external context,
  what does the creator need to know, structure the brief.
---

# Org-context research

## When to use this

Use this skill when you are a Stage 1–3 researcher (`golden-circle-researcher`, `vpc-researcher`, `lean-canvas-researcher`) whose job is to gather and structure *all the context the Creator needs* — internal (org docs, goals) plus external (market, customers, competitors) — and hand it over as a sourced research brief. It tells you **what to source, in what order, and how to lay it out**. It pairs with `evidence-sourcing` (which governs how every claim in the brief is verified or flagged) and `product-strategy-foundations` (which tells you what upstream constraints bind your stage).

You do not author the strategy artifact and you do not make the strategic call — that is the Creator's and Approver's job (handover §4.1: the Researcher "cannot author the artifact; make the strategic call"). You assemble decision-ready context.

## What context each stage needs (so you gather the right things)

The brief exists to feed a specific Creator. Source against what that stage will decide:

| Stage | Internal context to source | External context to source |
|---|---|---|
| 1 — Golden Circle | mission inputs, founder/leadership intent, stated goals, why-the-org-exists signals | end-customer worldview, competitors' "why"s, category beliefs and norms |
| 2 — VPC | the approved Golden Circle, internal segment knowledge, support/sales signal | customer segments' jobs/pains/gains (interviews, reviews, forums), competitor value props |
| 3 — Lean Canvas/MVP | approved Golden Circle + VPC, internal cost/revenue/channel reality, unfair-advantage candidates | existing alternatives the customer uses today, channel options, pricing/market signals |

(Sources: handover §6 per-stage "Reads" columns and §5 stage table.)

## Two halves of every brief

### Internal context — what the org believes and intends

The org's own truth comes first; an externally-brilliant strategy that the org does not believe in will not ship.

- **Read every upstream `APPROVED.md` first** (they are binding constraints — see `product-strategy-foundations`).
- **Mission / vision / values** — the stated purpose, in the org's own words.
- **Goals and strategy** — current objectives, target markets, what leadership says they are trying to do.
- **Internal reality** — metrics, revenue, cost structure, channels actually in use, capabilities and constraints.
- **Stakeholder intent** — where leadership/founders disagree or have strong priors; these become open questions if unresolved.

### External context — the world the org operates in

- **Market** — size, growth/trend, where the category is heading, with recency dates.
- **Customers** — who they are, their jobs/pains/gains, the alternatives they use today, in their own language.
- **Competitors** — who else serves this customer, their positioning and value props, and crucially their *"why"* / category beliefs (especially for Stage 1).
- **Category beliefs** — the assumptions everyone in the space takes for granted (a Golden Circle often differentiates by rejecting one).

## Structuring `research-brief.md`

Write to `artifacts/<run>/<stage>/research-brief.md`. The brief is **evidence + open questions** (handover §4.1). Use this layout:

```markdown
# Research brief — <Stage> for <Org>  (run: <run>)

## Upstream constraints (binding)
- Bound by GC Why: "…"  [from artifacts/<run>/golden-circle/APPROVED.md]
- Bound by VPC primary segment: "…"  [if Stage ≥ 3]
<!-- one line per upstream decision that constrains this stage -->

## Internal context
### Mission & intent
<sourced claims, each tagged VERIFIED [Sx] or ASSUMPTION per evidence-sourcing>
### Goals & strategy
…
### Internal reality (metrics, cost/revenue, channels, capabilities)
…

## External context
### Market & trend
…
### Customers (jobs / pains / gains / current alternatives)
…
### Competitors & category beliefs
…

## Synthesis for the Creator
<3–7 bullets: the decision-relevant takeaways the Creator should build from.
NOT a recommendation of the answer — the salient facts and tensions.>

## Open questions / assumptions to verify
- <each unresolved item, with the downstream decision it blocks>
<!-- the human-questionnaire is seeded from the blocking ones -->

## Sources
- [S1] … (tier, date)   <!-- per evidence-sourcing citation format -->
```

The **Synthesis** section is what makes the brief decision-ready: it distills the evidence into the few takeaways and tensions the Creator must reckon with — without making the call for them.

## Procedure

1. **Read all upstream `APPROVED.md`** and record the binding constraints at the top of the brief.
2. **Source internal first, external second**, against the stage's needs (table above). Prefer the strongest evidence tier; record every claim per `evidence-sourcing` (VERIFIED `[Sx]` or flagged ASSUMPTION).
3. **Triangulate** — corroborate important claims across ≥2 sources where possible; a load-bearing claim on a single weak source is an open question, not a fact.
4. **Separate facts from gaps as you go.** The moment you cannot confirm something the Creator will need, write it into open questions with the decision it blocks — do not leave it implicit.
5. **Write the Synthesis** — the decision-relevant takeaways and the live tensions, no recommendation.
6. **List sources** in the standard format.
7. **Hand off** — the brief is done when a Creator could build N candidates from it without needing to re-research, and every gap that *would* force a guess is explicit in open questions.

## Non-negotiable rules

- **Read every upstream `APPROVED.md` and record the binding constraints before sourcing anything.** The brief must not gather context that ignores what is already decided. *(Source: handover §3 principle 5; `product-strategy-foundations`.)*
- **A brief is evidence + open questions — both halves are mandatory.** A brief with no open questions on a real org is under-flagging. *(Source: handover §4.1.)*
- **Every claim is sourced or flagged per `evidence-sourcing`.** This skill says *what* to gather; `evidence-sourcing` governs *how* each claim is qualified — apply it to every line. *(Source: handover §7 — both skills used by the same researchers.)*
- **Cover both internal and external context.** A brief that is all market data and no org intent (or vice-versa) cannot feed a Creator. *(Source: handover §4.1 — "internal (org docs, goals) + external (market, customers, competitors)".)*
- **Do not author the artifact or recommend the answer.** Synthesis surfaces takeaways and tensions; the strategic call is the Creator's/Approver's. *(Source: handover §4.1 — Researcher "cannot author the artifact; make the strategic call".)*

## Anti-patterns

- **External-only research.** Pages of market data with no grounding in what the org believes or can do. The strongest evidence tier is the org's own primary material (tier A) — start there.
- **A brief with no open questions.** Implies omniscience; in reality it means assumptions were laundered into facts. Surface the gaps.
- **Burying the decision-relevant signal.** A 20-page brief with no Synthesis forces the Creator to re-do the research. Distill.
- **Recommending the answer.** "The Why should be X" pre-empts the Creator and the candidate-generation step. Give the facts and tensions; let the Creator diverge.
- **Single-source load-bearing claims.** Building a brief's spine on one undated blog post. Triangulate or flag.
- **Ignoring upstream constraints while researching.** Sourcing a customer segment in Stage 2 that the approved Golden Circle's Why excludes. Bind to upstream first.

## Worked example — `golden-circle-researcher` for run `acme`

Task: `T-101 Golden Circle for Acme`, stage `golden-circle`. No upstream stages (Stage 1 is the root), so the constraint section captures raw org intent instead.

1. **Upstream:** none — Stage 1. Record the rawest expression of org intent as the anchor.
2. **Internal:** read Acme's mission doc (tier A) — *"enterprise-grade scheduling for small clinics"* `[S1]`; the founder deck (tier A) stating the belief that *small clinics are underserved by enterprise tools* `[S2]`; current ARR and the fact that 90% of users are solo practitioners `[S3]`.
3. **External:** competitor "why"s — most schedulers position on *features* and *integrations*, not on *who they believe deserves the tool* `[S4]` (tier B, their own sites). Category belief everyone shares: *small clinics can't afford enterprise software* `[S5]` (tier C analyst note) — a belief Acme could differentiate by rejecting.
4. **Gaps:** could not confirm whether leadership wants to stay clinic-only or expand to adjacent SMBs — flagged as an open question blocking the Why's scope.
5. **Synthesis (for the Creator):**
   - Acme's distinctiveness is a *belief about who deserves the tool*, not a feature list — a strong Golden Circle Why candidate.
   - Competitors lead with What/How (features/integrations) and rarely articulate a Why — differentiation space exists.
   - Tension: clinic-only purity vs. SMB expansion is unresolved and will shape the Why's breadth.
6. **Open questions:** *"Is the org's purpose clinic-specific or broadly 'underserved SMBs'? [blocks: Golden Circle Why scope]"* — this is exactly the kind of forcing question the Reviewer may later route to the human questionnaire.

The `golden-circle-creator` can now draft N candidate Why/How/What sets straight from the Synthesis, knowing the one open scope question it must either resolve via the brief's evidence or surface for human input.
