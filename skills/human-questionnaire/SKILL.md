---
name: human-questionnaire
description: How a stage Reviewer in the product-strategy quad escalates to a human when it cannot reach a confident judgment — deciding when to set needs_human, writing 3-6 sharp decision-forcing questions (gstack office-hours style) each with why-it-blocks plus 2-4 suggested answers plus a free-text option, handing off to the Blocked board lane / @you, and feeding the answers back in as research context. Surface-agnostic — always write the questionnaire file; also render via AskUserQuestion when running in Cowork. Use whenever you are a *-reviewer agent and have set needs_human: true. Not the default loop (iterate via confidence-scoring first); humans are a fallback, not a bottleneck.
---

# Human questionnaire (the Reviewer's escalation valve)

This is the shared escalation playbook for all five stage **Reviewers**. When a Reviewer genuinely *cannot* judge — because of ambiguity, missing decision input, or conflicting org signals it has no authority to resolve — it stops guessing and asks the human a small set of sharp, decision-forcing questions. Modeled on gstack's `office-hours` forcing-question interrogation (handover §4.3, Appendix A). Humans are a fallback, **not** a per-cycle checkpoint (handover §3 principle 4).

## When to set `needs_human` (and when NOT to)

Set `needs_human: true` (in the [[confidence-scoring]] review JSON) only when one of these holds:
- **Irreducible ambiguity** — the candidates differ on a strategic choice you have no basis to decide (e.g. which of two customer segments is primary), and the brief doesn't settle it.
- **Missing decision input** — a fact or commitment only the human/org owns is absent (e.g. the actual mission, a pricing constraint, a non-negotiable).
- **Conflicting org signals** — the research brief or upstream artifacts point in incompatible directions and reconciling them is a *judgment call above your pay grade*.
- **Iteration cap reached** — the Reviewer↔Creator loop hit its cap (default 3 cycles) without a `ready` candidate (see [[confidence-scoring]]).

Do **NOT** escalate when:
- A candidate is simply *weak but fixable* — that's `iterate`, not `escalate` (a confidently-low score is a judgment, not a block).
- You're early in the loop and haven't tried iterating yet.
- You could resolve it by re-reading the brief or an upstream `APPROVED.md` yourself.

The bar: "*I cannot responsibly pick a direction with the information I have.*" Not "this could be better."

## How to write the questions (gstack office-hours style)

Write **3-6** questions — fewer than 3 means you probably could have decided yourself; more than 6 turns a forcing interrogation into a survey the human won't finish. Each question must be **decision-forcing**: answering it must actually unblock a specific Creator or Researcher move. Each question carries three parts:

- **(a) Why it blocks** — one line naming the exact downstream decision this gates ("this determines whether candidate 1 or 3 is even viable").
- **(b) 2-4 suggested answers** — concrete, mutually-exclusive options the human can pick by name (not "yes/no" unless the choice truly is binary). These map directly to `AskUserQuestion` options in Cowork.
- **(c) A free-text option** — always include an "Other / something we missed:" line, because the sharpest answer is often one you didn't anticipate.

Make questions **specific and concrete** — reference the actual candidates and the actual org, not abstractions. "Is differentiation important?" is a bad forcing question; "Candidate 1 bets on speed, candidate 3 on trust — which does <org> want to be known for, and why?" is a good one.

## Procedure (mechanical)

```
1. Confirm escalation is warranted (the bar above) — not just a weak cycle.
2. In the review JSON, set needs_human: true and action: escalate_human (see [[confidence-scoring]]).
3. Write artifacts/<run>/<stage>/questionnaire-{cycle}.md using the template below: 3-6 forcing questions,
   each with (a) why it blocks, (b) 2-4 suggested answers, (c) a free-text option.
4. Move the task to Blocked on tasks/BOARD.md, assignee @you, with a one-line blocker naming the questionnaire file.
5. Surface render:
     - In Cowork: also present the questions via AskUserQuestion (each question's suggested answers become the options;
       the free-text option becomes the "Other" field). The written file remains the canonical record.
     - In Claude Code: the human edits the questionnaire file in place (fills the answer lines).
6. On answers: append them to artifacts/<run>/<stage>/research-brief.md under a dated
   "## Human input (cycle N)" heading, so they become first-class research context.
7. Resume the loop at the right role:
     - answer supplies a STRATEGIC decision → resume at the Creator (regenerate/adjust candidates).
     - answer supplies a missing FACT → resume at the Researcher (re-source, update the brief), then Creator.
   Move the task off Blocked back into In Progress; reset the cycle counter only if the human re-scoped the stage.
```

## The questionnaire file template

```markdown
# Questionnaire — <stage> (cycle <n>)
> Blocking: <one line — what cannot proceed until these are answered>
> Task: T-<NNN>   ·   Run: <run-id>   ·   Raised by: <stage>-reviewer

## Q1. <sharp, decision-forcing question referencing the real candidates/org>
- **Why this blocks:** <the exact downstream decision this gates>
- Suggested answers:
  - [ ] A. <concrete option>
  - [ ] B. <concrete option>
  - [ ] C. <concrete option>
  - [ ] Other / something we missed: ____________________

## Q2. …
(3-6 questions total)
```

## How answers re-enter

Answers are not a side note — they become **research context**. Append them to `research-brief.md` under a dated `## Human input (cycle N)` heading and treat them with the same weight as sourced evidence (flagged as a human decision, per [[evidence-sourcing]] conventions where present). The loop then resumes at the Creator (strategic decision) or Researcher (missing fact). The next review cycle scores against the now-enriched brief.

## Surface-agnostic rule

**Always write the questionnaire file** — it is the canonical, auditable record regardless of surface (handover §4.3, §10). *Additionally*, when running in **Cowork**, render the same questions via `AskUserQuestion` (suggested answers → options; free-text → "Other"). In **Claude Code**, the human edits the file directly. Never rely on the interactive render alone; the file is the source of truth that survives the session.

## Non-negotiable rules

- **Escalate only on a true block**, never on a merely-weak candidate (handover §3 principle 4: humans are a fallback, not a bottleneck).
- **3-6 questions, every one decision-forcing** with (a) why-it-blocks, (b) 2-4 suggested answers, (c) a free-text option (handover §4.3).
- **Always write the file**; additionally render via `AskUserQuestion` in Cowork — file is canonical (handover §4.3, §10).
- **Move the task to Blocked / @you** with a named blocker — the board is the handoff, never memory (handover §3 principle 1; `CLAUDE.md` handoff rule).
- **Feed answers back into `research-brief.md`** as dated research context, then resume at Creator (strategy) or Researcher (fact) (handover §4.3).
- **Questions reference the actual candidates and org**, not abstractions — a generic question wastes the human's one interruption.

## Anti-patterns

- **Escalation as a crutch** — kicking every hard call to the human instead of iterating. Try the loop first; escalate only when you truly can't judge.
- **Survey sprawl** — 10 vague questions. Cap at 6; each must unblock a concrete move.
- **Yes/no forcing questions** for genuinely multi-way choices — give 2-4 named options instead.
- **No free-text option** — you'll miss the answer you didn't think of.
- **Interactive-only asking** (Cowork `AskUserQuestion` with no file) — the record vanishes when the session ends and the audit trail breaks.
- **Dropping answers into chat** instead of `research-brief.md` — the Creator/Reviewer next cycle won't see them as context.
- **Leaving the task in In Progress** while waiting on the human — it must sit in Blocked / @you so the board reflects reality.

## Worked example

Stage 2 (VPC) Reviewer, cycle 2. The three candidates each build a Value Proposition Canvas for a *different* customer segment, and the research brief names two plausible primary segments without ranking them. The Reviewer cannot score "fit" because *which segment is primary* is an org decision, not a rubric call → `needs_human: true`, `action: escalate_human`.

`questionnaire-2.md`:

> Blocking: cannot select a primary VPC until <org> names its primary segment for the MVP.

- **Q1. Which segment is the MVP's primary customer — solo founders (candidate 1), 5-15 person startups (candidate 2), or design agencies (candidate 3)?**
  - Why this blocks: the VPC's pain relievers and the downstream Lean Canvas channels differ entirely by segment; we can't pick a candidate without this.
  - A. Solo founders · B. 5-15 person startups · C. Design agencies · Other: ____
- **Q2. If two segments are near-equal, do we ship one VPC now and queue the other as a follow-on, or build both in parallel?**
  - Why this blocks: determines whether this stage produces one `APPROVED.md` or two (handover §10 recommends primary-now, others queued).
  - A. One now, queue the rest · B. Build the top two in parallel · Other: ____
- **Q3. Is there a segment we've missed that the org actually cares most about?**
  - Why this blocks: guards against optimizing the wrong canvas entirely.
  - A. No, these three are right · B. Yes (free text): ____

Task → **Blocked / @you**, blocker "awaiting primary-segment decision (questionnaire-2.md)". In Cowork these render as `AskUserQuestion`. When the human picks "B. 5-15 person startups" with the note "we're betting on team workflows," that goes into `research-brief.md` under `## Human input (cycle 2)`, and the loop resumes at the **Creator** to converge the candidates onto that segment.
