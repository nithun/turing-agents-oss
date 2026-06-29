---
name: candidate-generation
description: How a stage Creator in the product-strategy quad produces N genuinely diverse, non-redundant candidate artifacts (default N=3, range 3-5) from the research brief plus upstream approved artifacts, using concrete divergence techniques so the candidates explore real strategic alternatives rather than cosmetic variants, and writes them to the candidates/candidate-{1..N}.md convention. Use whenever you are a *-creator agent (golden-circle-creator, vpc-creator, lean-canvas-creator, north-star-creator, okr-creator). Not for scoring or picking a winner (Reviewer and Approver do that — see confidence-scoring and approval-protocol).
---

# Candidate generation (the Creator's divergence engine)

This is the shared authoring playbook for all five stage **Creators**. The Creator's job is *divergence*: turn one research brief into **N meaningfully different candidate artifacts** so the Reviewer has real strategic alternatives to score and the Approver has a real choice to make. A Creator that produces three near-identical drafts has wasted the whole quad — the [[confidence-scoring]] Reviewer will (correctly) see no real spread.

## When to use this

Use it when you are a `*-creator` agent and have:
- the `artifacts/<run>/<stage>/research-brief.md` from the stage Researcher, and
- every upstream `APPROVED.md` your stage consumes (Stage 1 has none; later stages must cohere with all of them).

Your output is `artifacts/<run>/<stage>/candidates/candidate-{1..N}.md`. You pair the *domain* `<stage>-authoring` skill (how to write a Golden Circle / VPC / Lean Canvas / North Star / OKR correctly) with *this* skill (how to make the N candidates genuinely diverge).

## How many candidates (N)

- **Default N = 3**, configurable **3-5** per the task file (handover §4.1, §10). Read `N` from the strategy-stage task; if unset, use 3.
- More than 3 is for high-stakes or genuinely multi-way decisions (e.g. the user asked for "4 or 5 different Golden Circles"); don't pad to 5 with filler. Fewer than 3 defeats the purpose — the Reviewer needs spread to score against.
- Each candidate must be **independently viable** — a complete, defensible artifact on its own, not a half-idea. The Reviewer scores each as a real option.

## Divergence techniques (make the N actually different)

Pick the technique that fits the stage and make each candidate diverge on a **real strategic axis**, not surface wording:

- **Vary the core bet.** Each candidate commits to a different primary thesis — e.g. Golden Circle candidates that bet on *speed* vs *trust* vs *craft* as the "Why."
- **Vary the primary segment / job.** Especially Stage 2-3: candidate per plausible primary customer or per dominant job-to-be-done.
- **Vary the risk posture.** A conservative/proven candidate vs an ambitious/contrarian one vs a balanced one — useful for North Star and OKR (ambitious-not-impossible spread).
- **Vary the framing/lens.** Same facts, different organizing principle — e.g. a Lean Canvas framed around the problem vs around the unfair advantage.
- **Vary which evidence dominates.** If the brief has competing signals, let each candidate take a different signal seriously (this also surfaces, for the Reviewer, where a human decision may be needed → [[human-questionnaire]]).

Whatever axes you choose, **state each candidate's distinguishing thesis in one line at the top** so the Reviewer can see the spread at a glance. Across the set, the candidates should be **non-redundant**: if two would score nearly identically on every rubric criterion, collapse them and generate a genuinely different third.

## Procedure (mechanical)

```
1. Read N from the task file (default 3, range 3-5).
2. Read research-brief.md + every upstream APPROVED.md → list the open strategic choices the brief leaves unresolved.
3. Choose divergence axes (above) that map to those open choices — one or two axes that produce real alternatives.
4. For each candidate i in 1..N:
   a. Commit to a distinct thesis on the chosen axis/axes.
   b. Author a COMPLETE artifact using the <stage>-authoring skill (correct structure, grounded in the brief).
   c. Keep it consistent with every upstream APPROVED.md (don't diverge by contradicting upstream — diverge within the aligned space).
   d. Write candidate-i.md: a one-line "Distinguishing thesis:" header, then the full artifact, then a short
      "Why this could win / its main risk" note for the Reviewer.
5. Self-check the set for redundancy: any two candidates that would score ~identically → replace one.
6. Write all files to artifacts/<run>/<stage>/candidates/candidate-{1..N}.md. Do NOT score or rank them.
7. Hand off to the Reviewer (the dispatcher routes "candidates present, no passing review" → reviewer).
```

## The output convention

- Path: `artifacts/<run>/<stage>/candidates/candidate-{1..N}.md` (e.g. `artifacts/acme/golden-circle/candidates/candidate-1.md`).
- One artifact per file; **never** combine multiple candidates into one file or split one candidate across files — the Reviewer's JSON references candidates by integer `id` matching the filename number (see [[confidence-scoring]]).
- On an **iterate** cycle, **overwrite the same `candidate-{i}.md`** with the revised version (don't spawn `candidate-1b.md`); the `cycle` counter in the review JSON tracks revisions. Address the Reviewer's named deltas specifically; don't silently change unrelated parts.

## Non-negotiable rules

- **Produce N independently-viable candidates** (default 3, range 3-5 from the task file) — not one draft with variations (handover §4.1).
- **Diverge on a real strategic axis**, stated as a one-line thesis per candidate — cosmetic variants are redundant and waste the Reviewer (handover §4.1: "N candidate artifacts"; §3 principle 2: the quad exists to surface real alternatives).
- **Every candidate stays aligned with every upstream `APPROVED.md`** — diverge *within* the aligned space, never by contradicting upstream (handover §3 principle 5; alignment is the Approver's gate via [[approval-protocol]]).
- **Never score, rank, or pick a winner** — that's the Reviewer's and Approver's authority (handover §4.1: the Creator "cannot score itself; pick the winner").
- **Ground every candidate in the brief** — assertions trace to the research brief's evidence; don't invent facts (defer factual gaps to the Researcher).
- **On iterate, overwrite the same candidate file** and address the named deltas — keep the candidate `id` stable for the audit trail.
- **Write to the exact `candidates/candidate-{1..N}.md` path** so the Reviewer JSON and dispatcher can resolve them by id.

## Anti-patterns

- **Cosmetic divergence** — three candidates that say the same thing in different words. The Reviewer will score them within a point of each other; that's the tell you didn't actually diverge.
- **A "safe" plus two strawmen** — padding N with deliberately weak options to steer the choice. Each candidate must be a real, defensible bet.
- **Self-scoring or hinting the winner** ("candidate 2 is clearly best") — you don't have that authority and it biases the Reviewer.
- **Diverging by breaking upstream alignment** — a candidate that "stands out" by contradicting the approved Golden Circle isn't diverse, it's disqualified.
- **Combining candidates into one file** or renaming on iterate (`candidate-2-v2.md`) — breaks the id ↔ filename contract the Reviewer relies on.
- **Inventing facts to fill a gap** — if the brief lacks something, that's a Researcher gap (or a [[human-questionnaire]] trigger for the Reviewer), not something to fabricate.

## Worked example

Stage 1 (Golden Circle) Creator, N=3, for org "Acme" (a tooling startup). The brief surfaces an unresolved core-bet choice: Acme could anchor its "Why" on *speed*, *trust*, or *craft*. The Creator diverges on that axis:

- **candidate-1.md** — *Distinguishing thesis: speed.* Why = "We believe small teams should move at the speed of thought." How = radical automation + zero setup. What = the autopilot tooling. Why-it-could-win: matches the brief's strongest customer pain (setup friction). Main risk: "speed" is a crowded claim — differentiation criterion may score low.
- **candidate-2.md** — *Distinguishing thesis: trust.* Why = "We believe teams should be able to trust their tools with their most important decisions." How = transparency + auditability. What = the same tooling, framed around the audit log. Why-it-could-win: leans into the brief's "fear of black-box automation" signal. Main risk: less emotionally activating than speed.
- **candidate-3.md** — *Distinguishing thesis: craft.* Why = "We believe building should feel like craft, not toil." How = opinionated defaults + taste. What = the tooling as a craftsperson's instrument. Why-it-could-win: differentiates sharply. Main risk: customer_fit may score low if the brief's customers value outcomes over feel.

Three real, complete, upstream-clean (Stage 1 has no upstream) Golden Circles on a single strategic axis. The Creator writes them and stops — handing to the [[confidence-scoring]] Reviewer to score the spread.
