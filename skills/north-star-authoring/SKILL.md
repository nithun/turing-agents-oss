---
name: north-star-authoring
description: >-
  How the Stage 4 Creator (north-star-creator) writes a North Star metric candidate artifact: the
  exact structure of a candidate file (the metric statement, the value rationale tied to the
  Golden Circle / VPC, the input-metric tree, the gameability note, the measurement definition),
  and the authoring checklist that the north-star-rubric scores one-for-one. Use whenever you are
  drafting or revising North Star candidates under artifacts/<run>/north-star/candidates/. Pair it
  with north-star-method (the theory of what makes a good North Star), candidate-generation (how
  to make the N candidates diverge), and metric-tree (how to build the input tree). Not for
  scoring (north-star-rubric) or final selection (approval-protocol). Trigger words: write a North
  Star, draft North Star candidate, North Star artifact format, value rationale, metric definition,
  input tree write-up, North Star authoring checklist.
---

# North Star authoring (the Creator's writing standard)

## When to use this

Read this when you are the `north-star-creator` and need to **write** (or, on an iterate cycle, revise) North Star metric candidates. This skill is the *HOW-to-write* half of the Stage 4 standard. Its counterparts:

- [[north-star-method]] — the *theory* (what a North Star is, the value-capture test, archetypes, gameability).
- [[north-star-rubric]] — the *scoring* half. **It is this checklist turned into scored criteria** — author to this checklist and the Reviewer's rubric becomes a formality you can predict.

Use it together with [[candidate-generation]] (produce N=3–5 genuinely divergent candidates) and [[metric-tree]] (build each candidate's input tree). Ground every claim in the research brief and keep every candidate aligned with the approved Golden Circle, VPC, and Lean Canvas + MVP per [[product-strategy-foundations]].

## What you are producing

N candidate files at `artifacts/<run>/north-star/candidates/candidate-{1..N}.md` (N from the task file, default 3, range 3–5 — see [[candidate-generation]]). Each candidate is **one complete, independently viable North Star proposal**: a single metric, its value rationale, its input tree, its gameability analysis, and its measurement definition. Do not score, rank, or hint a winner — that is the Reviewer's and Approver's job.

## The candidate file structure (author exactly this)

Each `candidate-{i}.md` has these sections, in order. The rubric criteria map onto them one-for-one (shown in brackets — see [[north-star-rubric]]):

```markdown
# North Star candidate {i} — <run>

**Distinguishing thesis:** <one line: the archetype / value-bet that makes THIS candidate different>   [for the Reviewer's spread check]

## 1. The metric
> **North Star:** "<the single metric, stated as a precise noun phrase with unit + cadence>"
e.g. "Confirmed appointments KEPT per clinic per week"
<one sentence: what a one-unit increase MEANS for a customer>          [→ value_capture]

## 2. Value rationale (the value-capture test, written out)
- What value this captures: <the customer value, in the customer's terms>           [→ value_capture]
- Tie to the Golden Circle Why: <quote/cite the approved Why this serves>            [→ alignment]
- Tie to the VPC: <which pain relievers / gain creators this metric reflects>        [→ alignment]
- Tie to the MVP: <why the MVP can plausibly move this metric>                        [→ alignment]
- Path to business success: <how sustained rises predict durable revenue/retention>  [→ value_capture]

## 3. Leading-vs-lagging
- Why this metric is LEADING (you can move it this period; lagging outcomes follow): … [→ leading_quality]
- The lagging outcome it predicts: <revenue / retention / etc.>                         [→ leading_quality]

## 4. Input-metric tree  (built per [[metric-tree]])
- Roll-up relationship: <North Star = … sum / product / funnel of the inputs>           [→ tree_quality]
- The 3–5 leading inputs, each with: name · why it's causal · why it's leading · measurable-now? · source/flag
  (a small diagram or table is fine)                                                    [→ tree_quality]

## 5. Gameability analysis
- "How a cynical team would game this": <the most plausible value-free way to pump it>  [→ gameability]
- Why this metric resists it (or what guardrail is needed): …                           [→ gameability]

## 6. Measurement definition
- Precise definition: <numerator / denominator / population / window — no ambiguity>     [→ measurability]
- Instrumentation: <can we measure it today? if not, what's needed — flag as open Q>     [→ measurability]
- Cadence + segment: <weekly? per-clinic? per active team?>                              [→ measurability]

## Why this could win / its main risk
<one short paragraph for the Reviewer — the candidate's strongest case and its weakest seam>
```

## Writing each section well

- **§1 The metric — state it as a precise, value-faithful noun phrase with unit and cadence.** "Confirmed appointments *kept* per clinic per week", not "appointments" or "engagement". Prefer **value-completion** language over **attempt** language (kept > booked, delivered > ordered) — this is where you defend against gameability at the source ([[north-star-method]]). One metric only.
- **§2 Value rationale — write the value-capture test out loud.** Don't assert "this captures value"; show that a one-unit rise *means a customer got the value the Golden Circle Why promises and the VPC delivers*, and sketch the path to durable business results. This section is your alignment proof; the Approver re-checks it against every upstream `APPROVED.md` ([[approval-protocol]]).
- **§3 Leading-vs-lagging — name the lagging outcome the metric predicts** and argue why your metric *precedes* it. If your candidate is itself fairly lagging (e.g. a 90-day retention number), say so and explain why it's still the best available leading-for-the-business proxy — or pick a more leading metric.
- **§4 Input tree — build it with [[metric-tree]], and state the roll-up math.** 3–5 leading inputs that a team can pull this period, each tested for causal/leading/independent/measurable/gameable/value-tied. The roll-up relationship (sum/product/funnel) is mandatory — a list of inputs with no stated relationship is decoration. Source every causal link or flag it ([[evidence-sourcing]]).
- **§5 Gameability — write the cynical-team note for every candidate.** This is not optional padding; it's the section the Reviewer scores most ruthlessly. If the cheapest way to move the metric doesn't deliver value, redesign the metric in §1 rather than hand-waving the risk away.
- **§6 Measurement — make it operational.** A North Star nobody can define precisely or instrument is an aspiration. Give numerator/denominator/population/window. If it can't be measured today, flag the instrumentation gap as an open question (a [[human-questionnaire]] trigger for the Reviewer), don't pretend it's ready.

## Divergence across the N candidates

Per [[candidate-generation]], the N candidates must diverge on a **real axis**, not wording. The natural Stage 4 axes:

- **By archetype** — an attention candidate vs an engagement candidate vs a production candidate (see [[north-star-method]]).
- **By value-completion depth** — a candidate at the "attempt" layer vs one at the "kept/delivered" layer of the same funnel (trades earlier-signal vs harder-to-game).
- **By breadth vs depth** — a candidate counting *how many* customers get value vs one counting *how much* value per customer.

State each candidate's bet in the `Distinguishing thesis` line so the Reviewer sees the spread.

## Procedure (mechanical)

```
1. Read the research-brief.md + the approved Golden Circle, VPC, and Lean Canvas+MVP APPROVED.md files.
2. Read N from the task file (default 3). Choose divergence axes (above) per [[candidate-generation]].
3. For each candidate i in 1..N:
   a. Pick the metric (§1) — precise, value-completion noun phrase, one metric, distinct thesis.
   b. Write the value rationale (§2) running the value-capture test and citing each upstream artifact.
   c. Establish leading-vs-lagging (§3).
   d. Build the input tree (§4) with [[metric-tree]] — state the roll-up math; source/flag each link.
   e. Write the gameability note (§5); if gaming is cheap+value-free, fix §1 and redo.
   f. Write the measurement definition (§6); flag any instrumentation gap as an open question.
   g. Add "Why this could win / its main risk".
4. Self-check the set for redundancy (two candidates that'd score alike → replace one).
5. Write each to candidates/candidate-{i}.md. On an iterate cycle, OVERWRITE the same file, addressing
   the Reviewer's named deltas; keep the candidate id stable (see [[candidate-generation]]).
6. Do NOT score or rank. Hand off to the north-star-reviewer.
```

## Non-negotiable rules

- **One metric per candidate, stated precisely with unit + cadence.** *(Source: handover §5 — single North Star; [[north-star-method]].)*
- **Every candidate carries an input-metric tree with a stated roll-up relationship.** The metric alone is an incomplete artifact. *(Source: handover §5 — "North Star metric + its input-metric tree"; [[metric-tree]].)*
- **Write the value-capture rationale explicitly and tie it to the Golden Circle, VPC, and MVP.** *(Source: handover §3 principle 5; §6 Stage 4 row.)*
- **Write a gameability note for every candidate; prefer value-completion metrics over attempt metrics.** *(Source: handover §6 Stage 4 rubric — "gameability".)*
- **Give an operational measurement definition; flag un-instrumentable metrics rather than asserting them.** *(Source: [[evidence-sourcing]]; this skill — a North Star must be measurable.)*
- **Produce N genuinely divergent, independently-viable candidates; never self-score or pick a winner.** *(Source: handover §4.1; [[candidate-generation]].)*
- **On iterate, overwrite the same candidate file and address the named deltas.** *(Source: [[candidate-generation]].)*

## Anti-patterns

- **Attempt-metric authoring.** Writing "appointments booked" because it's easier to instrument than "kept" — you've authored a gameable metric to save measurement effort.
- **Asserting alignment instead of showing it.** "This serves our Why" with no quote/citation. The Approver will fail it; write the tie-back explicitly.
- **A metric with no tree (or a tree with no roll-up math).** An incomplete Stage 4 artifact; the Reviewer's `tree_quality` criterion will floor it.
- **Skipping the gameability note** because the metric "feels safe". Every metric gets the cynical-team test in writing.
- **Vague measurement** ("we'll track engagement somehow"). Numerator/denominator/population/window or it's not authored.
- **Cosmetic divergence** — three candidates that are the same metric reworded. Diverge by archetype, value-depth, or breadth-vs-depth (see above).
- **Hinting the winner** ("candidate 2 is obviously best") — biases the Reviewer; you lack that authority.

## Worked example (run `acme`)

Brief + upstream as in [[north-star-method]]'s example (clinic no-show product). The Creator authors N=3, diverging by archetype/value-depth:

- **candidate-1.md** — *Distinguishing thesis: production / value-completion.* §1 metric: "Confirmed appointments **kept** per clinic per week." §2 ties directly to the Why ("never lose a patient to a missed appointment") and the VPC gain ("full, kept schedule"). §4 tree: active clinics × appts booked/clinic × confirmation rate × show rate (roll-up = funnel × frequency). §5: hard to game — a *kept* appointment can't be faked cheaply. §6: numerator = appointments with status=kept, denominator = clinic-weeks. Why-it-could-win: tightest value-fit; risk: show rate is partly outside Acme's control.
- **candidate-2.md** — *Distinguishing thesis: engagement / earlier-signal.* §1: "Patient confirmations completed per clinic per week." Earlier in the funnel → faster signal, but §5 flags higher gameability (auto-confirm without real patient intent) and a needed guardrail. Risk: leading but less value-faithful than "kept".
- **candidate-3.md** — *Distinguishing thesis: breadth.* §1: "Active clinics running a confirmed schedule each week." Counts reach of value rather than depth; §4 tree pivots to acquisition + activation inputs. Risk: a clinic with one kept appointment counts the same as one with fifty — value depth is invisible.

Three real North Stars on real axes, each fully authored to the section structure above. The Creator writes them and stops; [[north-star-rubric]] scores them next.
