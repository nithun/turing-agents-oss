---
name: golden-circle-authoring
description: >-
  How the golden-circle-creator writes an org Golden Circle artifact (Why / How / What)
  from the research brief — the exact structure, the wording standards for each ring, and
  the authoring checklist that the Reviewer later scores. Load this when you are the
  golden-circle-creator authoring candidate Golden Circles, paired with candidate-generation
  (to make the N candidates diverge) and golden-circle-theory (the methodology). The
  authoring checklist here is the same standard the golden-circle-rubric turns into scored
  criteria — keep them in sync. Trigger words: write a golden circle, draft why how what,
  golden circle creator, author org purpose, Stage 1 authoring.
---

# Golden Circle authoring (the Creator's writing standard)

This is how the **golden-circle-creator** turns a research brief into a written org
Golden Circle. It defines the artifact's structure and the wording standard for each
ring, expressed as a concrete authoring **checklist**. That checklist is deliberately
the same standard the Reviewer scores: every checklist item maps to a rubric criterion
in [[golden-circle-rubric]]. Author to the checklist and you author to the rubric.

Read [[golden-circle-theory]] for *what a good Golden Circle is*, and use
[[candidate-generation]] to make your N candidates genuinely diverge. This skill is the
*how to write each one well*.

## When to use this

Use it when you are the `golden-circle-creator` producing
`artifacts/<run>/golden-circle/candidates/candidate-{1..N}.md`. You apply it once per
candidate: each candidate is a *complete, independently-viable* Golden Circle authored to
this standard, differing on the strategic axis you chose via [[candidate-generation]].

Not for scoring (that's the Reviewer — [[golden-circle-rubric]]) or for picking the
winner (that's the Approver — [[approval-protocol]]).

## The artifact structure

Each `candidate-{i}.md` has this shape (the header lines support the quad machinery; the
body is the Golden Circle itself):

```markdown
# Golden Circle — candidate {i}

**Distinguishing thesis:** <one line — the strategic bet this candidate makes, per candidate-generation>
**Bound by upstream:** <Stage 1 is the root — write "none (root stage)">

## Why
<1–2 sentences: the belief/cause the org exists to advance. A belief a customer could share.>

## How
<2–4 bullets or 1–2 sentences: the distinctive principles/approach that bring the Why to life and differentiate this org.>

## What
<1–3 bullets: the concrete products/services — visibly a consequence of the How.>

## Inside-out sentence
> Because we believe <Why>, we <How>, which is why we make <What>.

## Evidence & sourcing
<each Why/How claim → a brief citation (org doc, customer signal) OR an explicit [ASSUMPTION] flag, per evidence-sourcing>

## Why this could win / main risk
<for the Reviewer: the candidate's strongest criterion and its likeliest weak criterion>
```

## The authoring checklist (= the rubric, pre-scoring)

Work this checklist for every candidate. Each item names the rubric criterion it feeds,
so authoring and review stay two sides of one standard ([[golden-circle-rubric]]).

1. **Clarity / inside-out coherence** → rubric `clarity`
   - [ ] The **Why is a belief**, not a restated What and not "to make money."
   - [ ] How and What are each one clear idea — no feature dumps, no committee mush.
   - [ ] The **inside-out sentence** ("Because we believe Why, we How, which is why we
     make What") actually reads true. If it doesn't, the rings aren't coherent — fix
     before moving on.
2. **Customer fit / resonance** → rubric `customer_fit`
   - [ ] The Why connects to a belief, fear, or aspiration a **real end customer** holds,
     traceable to the research brief's customer signal.
   - [ ] A customer in the target segment could plausibly say "yes, that's me / that's
     what I want" — not just an internal stakeholder.
3. **Differentiation** → rubric `differentiation`
   - [ ] The **How distinguishes this org** from others who could make the same What. A
     competitor could not sign the same How unchanged.
   - [ ] The differentiation is *true* (supported by org behavior/strategy), not merely
     asserted.
4. **Evidence / authenticity** → rubric `evidence`
   - [ ] Every Why/How claim is **cited to org context or customer signal**, or flagged
     `[ASSUMPTION]` (never silently asserted) — per [[evidence-sourcing]].
   - [ ] The Why/How are **authentic** to what the org actually is and does (founding
     story, real behavior), not aspirational fiction.

If a checklist item can't be satisfied because the *brief lacks the input*, that's a
Researcher gap — note it for the Reviewer (it may trigger a [[human-questionnaire]]);
do **not** invent the missing fact ([[candidate-generation]] rule).

## Procedure (mechanical)

```
1. Read golden-circle-theory + product-strategy-foundations + the research-brief.md.
   (Stage 1 is the root — no upstream APPROVED.md to bind to.)
2. Pick this candidate's distinguishing thesis via candidate-generation (e.g. speed vs trust vs craft).
3. Draft the Why: a one-belief sentence on that thesis. Sanity-check it is NOT a What and NOT profit.
4. Draft the How: the distinctive approach that enacts the Why and differentiates the org.
5. Draft the What: the concrete offering that the How produces.
6. Write the inside-out sentence and READ IT ALOUD — if it doesn't hold, rework the rings.
7. Walk the authoring checklist above; for every claim, attach a citation or an [ASSUMPTION] flag.
8. Add "Why this could win / main risk" for the Reviewer.
9. Write candidate-{i}.md in the structure above. Do NOT score or rank.
10. On an iterate cycle: overwrite the SAME candidate-{i}.md, addressing the Reviewer's
    named deltas (e.g. "customer_fit 60 → tie the How to brief pain X"); don't rename the file.
```

## Non-negotiable rules

- **Why before How before What — author inside-out.** Don't start from the product and
  reverse-engineer a Why. *(Source: [[golden-circle-theory]]; Sinek's inside-out
  ordering.)*
- **The Why is a belief, never a What, never "to make money."** *(Source:
  [[golden-circle-theory]]; handover §5 Stage 1.)*
- **The inside-out sentence must read true** before you ship the candidate — it is the
  coherence gate. *(Source: [[golden-circle-theory]] inside-out coherence rule.)*
- **Every claim is cited or flagged `[ASSUMPTION]`** — no silent assertions. *(Source:
  [[evidence-sourcing]]; handover §6 reviewer criterion "evidence".)*
- **Author to the checklist, which is the rubric.** Each candidate must be scorable
  against `clarity / customer_fit / differentiation / evidence`. *(Source:
  [[golden-circle-rubric]]; handover §7 pattern note: authoring + rubric are two sides of
  one standard.)*
- **Don't score, rank, or pick a winner** — produce N complete candidates and stop.
  *(Source: [[candidate-generation]]; handover §4.1.)*
- **On iterate, overwrite the same `candidate-{i}.md`** and address the named deltas only.
  *(Source: [[candidate-generation]] output convention.)*

## Anti-patterns

- **Reverse authoring** — writing the What first and back-filling a Why to match. It
  produces a Why-that-is-a-What every time.
- **The 3-paragraph essay** — burying the Why/How/What in prose so the rings can't be
  isolated. The Reviewer must be able to read each ring distinctly; keep them sectioned.
- **Aspirational How** — "we move fast and care deeply" with nothing in the brief
  behind it. Either cite the behavior or flag it `[ASSUMPTION]`.
- **Skipping the inside-out sentence** — it's the cheapest coherence check you have;
  authoring without it is how incoherent rings slip through.
- **Differentiating only in the What** — "ours has feature X." Differentiation belongs
  in the How; a What-level claim is a feature, not a distinctive approach.
- **Padding N with cosmetic variants** — see [[candidate-generation]]; three rewordings
  of one Why is not three candidates.

## Worked example

Acme (solo-practitioner clinic scheduling), candidate authored on the "trust" thesis:

```markdown
# Golden Circle — candidate 2

**Distinguishing thesis:** trust — clinicians should trust their tools with the income-critical job of filling the calendar.
**Bound by upstream:** none (root stage)

## Why
We believe a one-person clinic shouldn't lose income to no-shows just because it can't afford a front desk — small clinics deserve enterprise-grade scheduling they can trust.

## How
- Radically simple, mobile-first; set up in minutes with defaults a busy clinician can trust without training.
- Transparent automation: every reminder and reschedule is visible and reversible — no black box.

## What
- A mobile scheduling app with automated patient reminders and no-show recovery.

## Inside-out sentence
> Because we believe small clinics deserve trustworthy enterprise-grade scheduling, we make it radically simple and transparently automated, which is why we build a reminder-driven scheduling app.

## Evidence & sourcing
- "lose income to no-shows" → brief §2 customer-interview signal (3/5 clinics named no-shows as top revenue leak).
- "can't afford a front desk" → brief §2 segment economics.
- "trust without training" → [ASSUMPTION] — not yet evidenced; flagged for the Reviewer.

## Why this could win / main risk
Could win on customer_fit (directly names the top brief pain). Main risk: differentiation — "simple scheduling" is a crowded claim; the "transparent automation" How carries the distinctiveness and must be defended.
```

The Creator hands this (and the other N−1 candidates) to the Reviewer, who scores them
with [[golden-circle-rubric]] via [[confidence-scoring]]. Notice the checklist items map
1:1 to the criteria the Reviewer will score — that is the point.
