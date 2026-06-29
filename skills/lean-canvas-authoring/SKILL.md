---
name: lean-canvas-authoring
description: >-
  How the lean-canvas-creator writes a Stage 3 Lean Canvas candidate (the 9 blocks) and
  its derived MVP definition — the mechanical authoring procedure, the exact artifact
  template, and the self-check the Creator runs before handing off. This is the authoring
  side of the same standard the Reviewer scores with lean-canvas-rubric: the self-check
  list here is literally the rubric's criteria, so a canvas authored to this skill should
  pass the rubric. Read it when you are the lean-canvas-creator producing candidate-{1..N}.md
  files. Trigger words: write lean canvas, author canvas, 9 blocks template, MVP definition,
  candidate canvas, Stage 3 creator, canvas self-check.
---

# Lean Canvas authoring (the Creator's procedure)

## When to use this

Load this when you are the `lean-canvas-creator` turning the research brief + upstream artifacts into **N candidate Lean Canvases**, each with a derived MVP definition. It is the authoring counterpart of [[lean-canvas-rubric]] — the rubric is this skill's self-check turned into scored criteria, so if you author to the self-check here, you author to the rubric there. Use the theory in [[lean-canvas-method]] for *what the blocks mean*, [[candidate-generation]] for *how to make N diverse candidates*, and [[mvp-scoping]] for *how to scope the MVP from each canvas*. Orient with [[product-strategy-foundations]] first.

Do not use this skill to score (that is the Reviewer's [[lean-canvas-rubric]]) or to pick the winner (that is the Approver's [[approval-protocol]]).

## Inputs you must have before authoring

1. `artifacts/<run>/lean-canvas/research-brief.md` — the nine-block inputs, with VERIFIED/ASSUMPTION tags ([[evidence-sourcing]]).
2. `artifacts/<run>/golden-circle/APPROVED.md` — binding: the Why/How/What.
3. `artifacts/<run>/vpc/APPROVED.md` — binding: the primary segment, its jobs/pains/gains, the value proposition, pain relievers, gain creators.
4. The task file (stage, org, **N**, artifact dir). If N is unset, default 3 (range 3–5 per handover §10).

If any upstream `APPROVED.md` is missing, **stop and flag** — do not invent the constraint ([[product-strategy-foundations]]).

## Procedure (mechanical)

```
1. Restate the binding constraints. At the top of each candidate, write the GC Why/How/What
   and the VPC primary segment + top pains/gains in one line each (the downhill-alignment header).
2. Fill the 9 blocks in Maurya's order (see lean-canvas-method):
   Customer Segments + Problem (with existing alternatives) → UVP → Solution → Channels →
   Revenue + Cost → Key Metrics → Unfair Advantage (last).
   - Pair Problem↔Solution one-to-one.
   - Make the UVP restate the VPC value prop and express the GC How/What — do not invent a new tagline.
   - Tag any block resting on an unverified input with [ASSUMPTION] and link the brief's open question.
3. Derive the MVP (use mvp-scoping):
   - List the canvas's load-bearing assumptions.
   - Rank by risk = impact-if-wrong × uncertainty; name the single riskiest.
   - Define the smallest test of that assumption: artifact, success metric, kill/continue threshold.
4. Diverge across the N candidates (use candidate-generation): vary the *strategic bet*, not cosmetics —
   e.g. different primary problem ranking, different channel strategy, different riskiest-assumption read.
   No two candidates may be the same canvas reworded.
5. Run the self-check below on each candidate. Fix or honestly flag every miss before handing off.
6. Write each candidate to artifacts/<run>/lean-canvas/candidates/candidate-{i}.md using the template.
7. Hand all N to the Reviewer (do NOT score or rank them — that is the Reviewer's job).
```

## The artifact template (per candidate)

````markdown
# Lean Canvas candidate {i} — <org>, run <run>

## Binding upstream constraints
- GC Why: "<…>"
- GC How: "<…>"   GC What: "<…>"
- VPC primary segment: "<…>"; top pains: <…>; promised gain creators: <…>

## Lean Canvas (9 blocks)
| Block | Content |
|---|---|
| **Problem** (top 1–3) | 1) … 2) … 3) … |
| **Existing alternatives** | … (what the customer does today) |
| **Customer Segments** | primary: …; early adopters: … |
| **Unique Value Proposition** | <single clear message; restates VPC value prop> |
| **(High-level concept)** | <optional X-for-Y analogy> |
| **Solution** | 1) <addresses Problem 1> 2) <addresses Problem 2> 3) … |
| **Channels** | free: …; paid: … |
| **Revenue Streams** | model + rough pricing |
| **Cost Structure** | main costs |
| **Key Metrics** | the few numbers that show the model works |
| **Unfair Advantage** | <real moat, or honest "none yet" + plan> |

## Coherence notes
- Problem↔Solution pairing: <how each problem maps to a solution bullet>
- UVP trace: <which VPC value-prop line it restates; which GC How it expresses>
- Open assumptions (from brief): <list, each tagged>

## MVP definition (derived)
- **Riskiest assumption under test:** <one sentence>
- **Why it is riskiest:** impact-if-wrong = <…>, uncertainty = <…>
- **Smallest test (the MVP):** <artifact — may be non-code>
- **Success metric + threshold:** <metric>; continue if <…>, kill/pivot if <…>
- **What it deliberately does NOT build:** <the scope explicitly cut>
````

## The self-check (this IS the rubric, pre-scored)

Run every item before handoff. Each maps to a [[lean-canvas-rubric]] criterion — if you can answer "yes" to all, the canvas should clear the gate.

- **canvas_coherence** — Are all 9 blocks filled (or flagged)? Is Problem↔Solution one-to-one? Do Channels reach the named Segment? Is there a plausible Revenue − Cost story? Do Key Metrics measure the actual loop?
- **problem_solution_fit** — Is each problem a *real, evidenced* pain of the **VPC's segment** (not generic)? Does the Problem block name existing alternatives? Does each solution bullet actually address its problem with the *smallest* feature?
- **mvp_focus** — Does the MVP test the **single riskiest assumption** (not "phase 1")? Is it the *smallest* artifact that could falsify it? Does it state a success metric and a kill/continue threshold?
- **upstream_alignment** — Does the UVP restate the VPC value prop? Does every block respect the GC Why/How/What and the VPC segment? Is there any block that silently contradicts an upstream artifact? (If so, fix it or re-open upstream — never ship the contradiction.)
- **evidence_quality** — Is every factual input either VERIFIED with a citation or tagged [ASSUMPTION] and linked to an open question ([[evidence-sourcing]])? No naked claims.

## Non-negotiable rules

- **Author N diverse candidates; never score or rank them.** Divergence is your job; convergence is the Reviewer's. *(Source: handover §4.1 — the Creator "cannot score itself or pick the winner".)*
- **Every candidate carries the binding-constraints header and the coherence notes.** This makes the Reviewer's alignment check a verification, not an investigation. *(Source: [[product-strategy-foundations]] procedure step 3.)*
- **Fill all 9 blocks or flag the gap; pair Problem↔Solution one-to-one.** *(Source: [[lean-canvas-method]]; Maurya.)*
- **The UVP restates the VPC value prop — do not invent a new one.** *(Source: handover §3 principle 5 — alignment flows downhill.)*
- **The MVP tests the riskiest assumption with the least build, and states a kill/continue threshold.** An MVP with no falsifiable threshold is not an MVP. *(Source: handover §6; [[mvp-scoping]].)*
- **Tag every unverified input [ASSUMPTION] and link the open question.** No naked claims in a candidate. *(Source: [[evidence-sourcing]]; L-008.)*
- **Run the full self-check before handoff.** Handing an un-self-checked candidate to the Reviewer wastes a review cycle against the iteration cap. *(Source: this skill; mirrors [[lean-canvas-rubric]].)*

## Anti-patterns

- **Cosmetic divergence.** Three candidates that differ only in wording. Vary the *strategic bet* — see [[candidate-generation]].
- **New tagline syndrome.** Writing a fresh UVP that ignores the approved VPC value proposition.
- **MVP = feature subset.** Scoping "the app, but fewer screens" instead of the smallest test of the riskiest assumption.
- **Empty Unfair Advantage filled with a feature.** Write an honest "none yet, here's the plan" rather than faking a moat.
- **Self-scoring.** Adding your own confidence number or picking a favorite — that pre-empts the Reviewer and Approver.
- **Skipping the binding-constraints header** so the alignment trace is missing — the Reviewer then has to reconstruct it and may fail it.

## Worked example — authoring candidate 2 for Acme

Brief says no-show pain is VERIFIED [S5][S6]; willingness-to-pay at $49/mo is an ASSUMPTION (open question, blocks Revenue). Candidate 1 bet that *price* was the riskiest assumption. For divergence, **candidate 2 bets that channel reach is riskiest** — solo practitioners are hard to reach at low CAC.

- Binding header: GC Why/How/What + VPC segment, as above.
- 9 blocks: same Problem/Segment, but Channels emphasizes dental-association partnerships, and Key Metrics adds "cost-per-activated-clinic."
- MVP: instead of a concierge no-show test, candidate 2's MVP is a **single-channel landing-page test** — run one association-newsletter ad to a waitlist page and measure cost-per-signup against a threshold ("continue if CPA < $30, else the channel assumption is falsified").
- Self-check: all 9 filled; Problem↔Solution paired; UVP restates VPC value prop; MVP tests the *channel* assumption with the least build and has a kill threshold; the $49 price stays tagged [ASSUMPTION]. Passes the self-check → handed to the Reviewer alongside candidates 1 and 3.

Because the self-check is the rubric, the Reviewer's [[lean-canvas-rubric]] scoring on candidate 2 should largely confirm what the Creator already verified — the two skills are the same standard seen from each side.
