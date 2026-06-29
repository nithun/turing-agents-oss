---
name: problem-validation
description: >-
  How the lean-canvas-researcher validates that the Problem block of a Stage 3 Lean Canvas
  is real — distinguishing a genuine, painful, frequent problem from a feature wish or a
  founder assumption. Covers ranking the top 1–3 problems, mandatorily surfacing the
  customer's existing alternatives (what they do today), the problem-interview discipline,
  and the three tests a problem must pass (real, painful enough to switch, this segment's).
  Read it when you are the lean-canvas-researcher assembling the Stage 3 research brief.
  Trigger words: problem validation, existing alternatives, problem interview, real problem,
  pain ranking, switching cost, problem-solution fit, top problems, Stage 3 research.
---

# Problem validation (the Researcher's discipline for the Problem block)

## When to use this

Load this when you are the `lean-canvas-researcher` building the Stage 3 research brief — specifically the inputs to the canvas's **Problem** and **Existing Alternatives** blocks. It tells you how to establish that a problem is *real* and *worth solving* before the Creator builds a canvas on top of it. Use it with [[evidence-sourcing]] (which governs how you tag what you find) and [[org-context-research]] (where to look). The upstream VPC pains/gains ([[product-strategy-foundations]]) are your starting point — this skill is how you pressure-test them into validated, ranked problems.

Do not use this skill to author the canvas (that is [[lean-canvas-authoring]]) or to scope the MVP (that is [[mvp-scoping]]). This is problem research.

## Why this matters: the #1 cause of product failure

The most common reason products fail is **building something nobody has a strong enough problem to switch for.** A Lean Canvas inherits its validity from its Problem block — if the problem is a founder's assumption dressed as fact, every block below it is built on sand, and the Reviewer's `problem_solution_fit` and `evidence_quality` scores ([[lean-canvas-rubric]]) will (correctly) punish it. Your job is to hand the Creator problems that have *survived contact with reality*.

## The three tests a problem must pass

A problem belongs in the top-3 only if it passes all three:

1. **Real** — customers actually experience it, evidenced (interviews, support tickets, observed behavior), not inferred. *(Tier A–C in [[evidence-sourcing]]; tier E inference is an ASSUMPTION, not a validated problem.)*
2. **Painful enough to switch** — they are *already doing something* about it (a workaround, a competing tool, manual effort). A problem with no existing alternative is usually not painful enough to act on. This is why **existing alternatives are mandatory**: they are the proof of pain.
3. **This segment's** — it is the VPC's *primary segment's* problem, not "everyone's." "Businesses want efficiency" fails this test; "solo-practitioner clinics lose revenue to no-shows" passes.

## Existing alternatives are mandatory (and diagnostic)

For every top problem, you must record **what the customer does today** — the existing alternative. This is not optional color; it is the single best evidence that the problem is real:

- A strong existing alternative (they pay for a competitor, or burn real hours on a workaround) = the problem is painful and there is a switching opportunity.
- A weak/absent alternative (they shrug and live with it) = the problem may not be painful enough — flag it, do not promote it to the top-3 on assumption.
- The existing alternative also reveals the **switching cost** and the bar your solution must clear ("better than a free phone call" is a higher bar than it sounds).

Capture, per problem: the alternative, roughly what it costs the customer (money/time/frustration), and why it is inadequate.

## Procedure (mechanical)

```
1. Start from the VPC's profiled pains (upstream APPROVED.md) as candidate problems.
2. For each candidate problem, gather evidence of REALITY:
   - problem interviews (past behavior, not hypotheticals — "tell me about the last time…"),
   - support tickets / reviews / forum complaints,
   - observed or measured behavior (e.g. internal metrics, churn reasons).
   Tag every finding VERIFIED/ASSUMPTION per evidence-sourcing.
3. For each, record the EXISTING ALTERNATIVE and its cost to the customer. No alternative found → flag it.
4. Apply the three tests (real / painful-enough-to-switch / this-segment's). Drop or flag failures.
5. RANK the survivors. Pick the top 1–3 by (frequency × intensity × segment-fit). Note the ranking rationale.
6. List open questions: any problem resting on an ASSUMPTION goes to the brief's open-questions list,
   annotated with the downstream decision it blocks (usually the canvas Problem block / the MVP's
   riskiest assumption).
7. Write the validated, ranked problems + existing alternatives into the research brief.
```

## Problem-interview discipline (the reliable signal)

When the evidence is interviews, the quality of the signal depends entirely on technique:

- **Ask about the past, not the future.** "Tell me about the last time you had this problem" yields behavior; "Would you use a tool that…" yields polite lies.
- **Listen for what they already do** (the existing alternative) and what it costs them — that is the pain signal.
- **Do not pitch.** The moment you describe your solution, the interview is contaminated; you will hear approval, not truth.
- **Count and rank, don't cherry-pick.** One vivid quote is not validation; look for the pain that recurs across interviews.

## Non-negotiable rules

- **Every top problem records its existing alternative.** A problem with no "what they do today" is unvalidated — flag it, do not promote it. *(Source: handover §6 Stage 3 researcher — "problem + existing alternatives"; [[lean-canvas-method]].)*
- **A problem is VERIFIED only with tier A–C evidence; inference is an ASSUMPTION.** No founder-assumption problems presented as fact. *(Source: [[evidence-sourcing]]; L-008.)*
- **Problems must be the VPC primary segment's, not generic.** "Everyone has this" fails the segment test. *(Source: [[product-strategy-foundations]] downhill map — bound by the VPC segment.)*
- **Rank to the top 1–3 with a stated rationale.** The canvas Problem block holds at most three; hand a ranked, justified shortlist, not a dump. *(Source: [[lean-canvas-method]] — "top 1–3 problems".)*
- **Pain-to-switch, not just pain.** Evidence of an existing alternative (cost in money/time/frustration) is the bar; a problem people live with quietly is not top-3 material. *(Source: this skill's three tests.)*
- **Unvalidated problems go to open questions, annotated with what they block.** *(Source: [[evidence-sourcing]] open-questions discipline.)*

## Anti-patterns

- **Solution in search of a problem.** Reverse-engineering a problem to justify a feature the team wants to build.
- **Leading interviews.** "Wouldn't it be great if…" — manufacturing consent. Ask about past behavior only.
- **Skipping existing alternatives.** Without them you cannot tell a painful problem from a mild annoyance, and the switching-cost risk stays invisible.
- **Generic problems.** "Companies need to save time/money." True of everything; validates nothing. Anchor to the segment.
- **One-quote validation.** Treating a single enthusiastic interviewee as proof. Look for recurrence across the sample.
- **Burying the assumption.** Presenting an inferred problem as validated because it fits the narrative — exactly what [[evidence-sourcing]] forbids.

## Worked example — Acme Stage 3 problem brief

Candidate problems from the VPC (solo-practitioner clinics):

1. **Patient no-shows lose revenue.** Evidence: 2 clinic-owner interviews citing no-shows as #1 cost [S5], analyst note putting loss at 8–12% [S6] → tier B+C, **VERIFIED**. Existing alternative: manual phone-call reminders by front-desk staff (costs ~5 hrs/week, still 20%+ no-show rate) → strong alternative, real pain. Passes all three tests → **top problem #1.**
2. **Front-desk time wasted on manual reminders.** Same interviews quantify the hours → VERIFIED. Existing alternative: the staff time itself. Painful, segment-specific → **#2.**
3. **Existing scheduling tools are enterprise-priced/complex.** Interviews mention it; ties to the GC Why ("clinics deserve enterprise-grade scheduling [at their scale]") → **#3**, alternative = "do without / spreadsheets."
4. **(Dropped)** "Clinics want better analytics." One interviewee mentioned it; no existing alternative found, low recurrence → fails the pain-to-switch test → moved to open questions, not the top-3.

Open question carried forward: *willingness to pay for reminders (~$49/mo?) unconfirmed* — flagged as blocking the canvas Revenue block and the MVP's pricing assumption ([[mvp-scoping]]). The Creator now builds the Problem block on three validated, ranked, alternative-backed problems, and the Reviewer can score `problem_solution_fit` and `evidence_quality` directly off these tags.
