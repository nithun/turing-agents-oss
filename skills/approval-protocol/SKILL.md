---
name: approval-protocol
description: How a stage Approver in the product-strategy quad runs the final gate — confirm a candidate clears the >=80 confidence threshold, run an independent alignment pass against EVERY upstream APPROVED.md, select exactly one winner, write the canonical APPROVED.md with an approval record, seed the next stage's Backlog task, or send the work back with a routed reason. Use whenever you are a *-approver agent (golden-circle-approver, vpc-approver, lean-canvas-approver, north-star-approver, okr-approver). Not for assigning the confidence score (that is the Reviewer's job — see confidence-scoring) or authoring content (the Creator's job).
---

# Approval protocol (the Approver's final gate)

This is the shared decision procedure for all five stage **Approvers**. The Approver is the conservative last check before a stage's artifact becomes canonical and unblocks the next stage. It does not score (the Reviewer did that) and it does not write content (the Creator did that) — it *verifies, selects exactly one winner, and commits the result*, or it sends the work back with a precise, routed reason.

## When to use this

Use it when you are a `*-approver` agent and the Reviewer has handed you a review with `action: approve_candidate_X`. You will have:
- the winning candidate (`artifacts/<run>/<stage>/candidates/candidate-X.md`),
- the review JSON + prose (`review-{cycle}.md`, see [[confidence-scoring]]),
- **every upstream `APPROVED.md`** (Stage 1 has none; Stage 5 has four).

Your output is the stage's canonical `artifacts/<run>/<stage>/APPROVED.md` plus an approval record, or a send-back.

## The two gates you enforce

1. **The confidence gate (>=80).** Re-read the review JSON. The recommended candidate's `weighted` must be `>= 80` and its `upstream_aligned` must be `true`. You may **never** approve below 80 or with `upstream_aligned: false` (handover §4.4: the Approver "cannot approve below threshold or with unresolved upstream conflict").
2. **Your own independent alignment pass.** The Reviewer's alignment check is a tripwire; yours is the authoritative one. Read **every** upstream `APPROVED.md` and ask, concretely: *does this candidate actually serve the approved Golden Circle / customer profile / value proposition / Lean Canvas / North Star above it?* Not "does it avoid contradicting" — "does it positively cohere and advance the chain." (Handover §4.4 step 2; §3 principle 5: alignment flows downhill, and the Approver is the enforcement point.)

Both gates must pass. If either fails → send back (see routing below).

## Procedure (mechanical)

```
1. Read the review JSON → confirm action is approve_candidate_X; note the recommended X and its weighted score.
2. Confidence gate: weighted >= 80 AND upstream_aligned == true. If not → send back to Reviewer (scoring miss).
3. Re-read candidate-X.md in full (don't trust the summary).
4. Independent alignment pass: read EVERY upstream APPROVED.md; for each, write one explicit line —
   "serves <upstream point>: yes/no, because…". Any "no" that is a content gap → send back to Creator;
   any "no" that is a genuine strategic conflict between stages → send back to human.
5. Single-winner selection: select exactly ONE candidate. Normally that is X. You MAY select a different
   ready candidate if your alignment pass shows it coheres better — but you may never invent or merge candidates,
   and you may never select a non-ready one. Record why if you deviate from the Reviewer's pick.
6. Both gates pass → write artifacts/<run>/<stage>/APPROVED.md:
   - the canonical artifact content (copied/lightly-formatted from the winning candidate — you do not rewrite it), then
   - the approval record block (format below).
7. Move the task to Done on tasks/BOARD.md; append the audit entry (audit.jsonl).
8. Seed the next stage: create the next stage's Backlog task (tasks/task.sh) seeded with a link to THIS APPROVED.md
   as its upstream input. (Stage 5 approver: mark the whole pipeline complete instead of seeding.)
9. Either gate fails → do NOT write APPROVED.md; send back per the routing table with a written reason.
```

## The approval record format

Append this to `APPROVED.md` after the artifact content (so the canonical file carries its own provenance):

```markdown
## Approval record
- approved_by: <approver-agent-name>
- approved_at: <YYYY-MM-DDTHH:MMZ>
- winning_candidate: candidate-<X>
- confidence: <weighted score from the review JSON>
- review: review-<cycle>.md
- upstream_checked: [golden-circle/APPROVED.md, vpc/APPROVED.md, …]   # every upstream artifact you verified
- rationale: <2-4 sentences: why this candidate, how it serves each upstream artifact, why it cleared the gate>
- next_stage_seeded: T-<NNN>   # the Backlog task you opened (or "pipeline-complete" for Stage 5)
```

This is the who / when / score / rationale record required by handover §4.4 step 3.

## Next-stage Backlog seeding

On a successful approval (handover §4.4 step 3, §8):
- Open the **next stage's** Backlog task via `scripts/task.sh add "<Stage N+1> for <org>" <next-stage>-researcher` (or the strategy-stage template), and link **this** `APPROVED.md` as the upstream input the next researcher must read.
- Carry forward the run id / `org` / candidate-count `N` so the next stage stays in the same `artifacts/<run>/` folder.
- The **Stage 5 (OKR) Approver** has no next stage — instead mark the whole pipeline complete on the board and note it in the audit entry.

## Send-back routing (who fixes what)

Route the send-back to exactly the role that can fix the failure (handover §4.4 step 4):

| Failure type | Symptom | Route to |
|---|---|---|
| **Scoring miss** | `weighted < 80`, or the review's math/criteria look wrong, or the recommendation is internally inconsistent | **Reviewer** — re-score / re-run the cycle |
| **Content miss** | Score is fine but the candidate has a real content gap or a fixable misalignment with an upstream artifact | **Creator** — revise the candidate with the named gap |
| **Strategic conflict** | Two approved stages genuinely conflict (an upstream artifact appears wrong, not the candidate) — no in-pipeline fix exists | **Human** — via [[human-questionnaire]]; task → Blocked / @you |

Every send-back carries a **written reason** naming the specific gate that failed and the specific point of failure. Honor the iteration cap: if a Reviewer/Creator send-back would exceed the stage's cap (default 3 cycles, see [[confidence-scoring]]), route to human instead of looping.

## Non-negotiable rules

- **Never approve below 80 or with `upstream_aligned: false`** (handover §4.4 — the Approver's defining constraint).
- **Always run your own alignment pass against EVERY upstream `APPROVED.md`** — not just the immediate parent (handover §4.4 step 2: "every `APPROVED.md` from upstream stages").
- **Select exactly one winner.** No merges, no "approve all three," no inventing a new candidate (handover §4.1: the Approver "selects exactly one").
- **Never rewrite content into `APPROVED.md`.** You canonicalize the winning candidate; authoring is the Creator's job (handover §4.1). Light reformatting is fine; new strategic content is not.
- **Always write the approval record** (who/when/score/rationale + upstream_checked) so the artifact is self-documenting (handover §4.4 step 3).
- **Always seed the next stage on approval** (except Stage 5) — a Done stage that doesn't open the next Backlog row stalls the pipeline (handover §4.4 step 3, §8).
- **Every send-back names the gate and the reason and routes to the right role** (handover §4.4 step 4). No silent rejections.
- **Log to `audit.jsonl` on completion** — the approval is the squad's most important transition event (handover §8).

## Anti-patterns

- **Rubber-stamping the Reviewer.** The Reviewer's `approve_candidate_X` is a recommendation; your independent alignment pass is the point of the role. Re-read the candidate yourself.
- **Checking only the immediate parent stage.** A North Star can satisfy the Lean Canvas yet betray the Golden Circle — check the whole chain.
- **Approving a 79 "because it's close."** The gate is the gate. Send it back to iterate (or escalate at the cap).
- **Merging candidates to get the best of each.** That destroys the single-winner discipline and the audit trail; pick one and send the rest back as iterate notes if needed.
- **Forgetting to seed the next stage**, leaving a Done task with no successor — the pipeline silently halts.
- **Sending back without a routed reason** — the receiving role can't act on "rejected."

## Worked example

Stage 3 (Lean Canvas → MVP) Approver. The Reviewer hands `action: approve_candidate_2`, `weighted: 86`, `upstream_aligned: true`. Upstream: `golden-circle/APPROVED.md` and `vpc/APPROVED.md`.

1. Confidence gate: 86 ≥ 80, aligned true → passes.
2. Re-read `candidate-2.md` (the full 9-block canvas + MVP scope).
3. Independent alignment pass:
   - *serves the Golden Circle's "Why" (make small teams operate like large ones):* yes — the MVP's first slice is the board+dispatcher loop, which directly embodies that Why.
   - *serves the VPC's primary profile (the time-strapped founder) pains/gains:* yes — the MVP's riskiest-assumption-first scope targets the "no time to set up tooling" pain.
4. Both pass → select candidate-2 (no deviation from the Reviewer's pick).
5. Write `lean-canvas/APPROVED.md` = the canonical Lean Canvas + MVP definition, then the approval record (`approved_by: lean-canvas-approver`, `confidence: 86`, `winning_candidate: candidate-2`, `upstream_checked: [golden-circle/APPROVED.md, vpc/APPROVED.md]`, `rationale: …`, `next_stage_seeded: T-104`).
6. Move T-103 to Done; append the audit entry.
7. Seed Stage 4: `task.sh add "North Star for Acme" north-star-researcher`, linking `lean-canvas/APPROVED.md`.

Counter-example (send-back): same setup but the alignment pass finds the MVP scope quietly serves a *second* customer segment the VPC never approved. Score is fine, content is wrong → **content miss → send back to the Creator**: "MVP block scopes for the enterprise-admin segment; the approved VPC profile is the solo founder. Re-scope to the approved profile or open a follow-on Backlog task for the second segment." No `APPROVED.md` is written this cycle.
