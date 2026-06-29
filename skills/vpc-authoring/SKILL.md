---
name: vpc-authoring
description: >-
  How the vpc-creator writes a candidate Value Proposition Canvas for Stage 2 — building the
  Value Map (products & services, pain relievers, gain creators) and pairing it with the chosen
  Customer Profile so the two sides demonstrably fit. Covers the exact artifact structure, the
  authoring checklist (the same items the vpc-rubric scores), and how to keep each candidate
  inside the approved Golden Circle. Use when you are the vpc-creator turning the research brief
  into candidates/candidate-{1..N}.md. Pair with candidate-generation (how to diverge across N)
  and fit-mapping (how to prove fit). Trigger words: write a VPC, value proposition canvas,
  value map, pain relievers, gain creators, products and services, author the value proposition,
  VPC left side, draft the value proposition.
---

# VPC authoring (the Creator's Value Proposition Canvas standard)

This is the Stage 2 authoring skill — how the `vpc-creator` writes a candidate Value Proposition Canvas. The VPC has two sides: the **Customer Profile** (right — already characterized by [[customer-profiling]] + [[jobs-pains-gains]] in the brief) and the **Value Map** (left — *you build this*). Your job is to author the Value Map and pair it with the profile so the two **fit** ([[fit-mapping]]). This skill is the authoring half of the Stage 2 standard; its scoring half is [[vpc-rubric]] — **the rubric is literally this checklist turned into scored criteria, so satisfy every checklist item here and the rubric scores high by construction.**

## When to use this

Use it when you are the `vpc-creator` and have:
- `artifacts/<run>/vpc/research-brief.md` with the Customer Profile(s) and the ranked jobs/pains/gains shortlist, and
- the approved `artifacts/<run>/golden-circle/APPROVED.md` (your binding upstream constraint).

Load [[product-strategy-foundations]] first. Produce `artifacts/<run>/vpc/candidates/candidate-{1..N}.md` — use [[candidate-generation]] to make the N candidates genuinely diverge (typically on which primary segment, which top job, or which value-bet to lead with). Hand off to the `vpc-reviewer`, who scores you with [[vpc-rubric]].

## The Value Map — the three building blocks (Osterwalder)

The Value Map mirrors the Customer Profile, block for block:

- **Products & Services** — the bundle your value proposition is built around (the *What*, from the Golden Circle). What you offer that the customer engages with. Not features — the offering. Each should enable a relief or a gain.
- **Pain Relievers** — how your offering kills or reduces specific customer **pains** (from the profile). Each reliever must name *which ranked pain* it addresses. You don't need to relieve every pain — relieve the **severe/frequent** ones; say which you deliberately don't.
- **Gain Creators** — how your offering produces specific customer **gains**. Each must name *which ranked gain* it creates. Prioritize required/expected gains first, then the desired/unexpected delighters that differentiate.

## The authoring checklist (mirror of the rubric)

Author every candidate to satisfy all six items. Each maps to a [[vpc-rubric]] criterion (named in brackets):

```
[A] CUSTOMER PROFILE present & accurate  →  rubric: profile_accuracy
    - Restate the chosen segment and its ranked jobs/pains/gains shortlist (from the brief).
    - Profile is from the customer's POV, one segment only, items ranked. Don't invent new pains here.

[B] VALUE MAP complete  →  rubric: canvas_completeness
    - All three blocks filled: products & services, pain relievers, gain creators.
    - Every pain reliever cites the ranked pain it relieves; every gain creator cites the ranked gain.

[C] FIT demonstrated  →  rubric: fit_quality
    - Explicitly map relievers→pains and creators→gains (use fit-mapping). State the fit type
      reached (problem-solution fit claimed; product-market / business-model fit noted as later stages).
    - Cover the TOP-RANKED pains and gains; unaddressed top items are called out, not hidden.

[D] DIFFERENTIATION clear  →  rubric: differentiation
    - State why this value map beats the customer's current alternative for the top pain/gain.
    - The differentiation must express the Golden Circle HOW (the distinctive approach).

[E] GOLDEN-CIRCLE ALIGNMENT  →  rubric: upstream_alignment (hard pass/fail)
    - One line each: products express the What; differentiation expresses the How; the whole
      value prop serves the Why. A candidate that contradicts the GC is dropped before handoff.

[F] EVIDENCE & ASSUMPTIONS  →  rubric: evidence
    - Every reliever/creator that claims a customer outcome is backed by brief evidence or flagged
      [ASSUMPTION] (the riskiest assumptions become Stage 3's MVP test targets).
```

## Procedure (mechanical)

```
1. Read the brief's Customer Profile(s) + ranked shortlist, and the approved Golden Circle.
   Restate binding constraints (GC Why/How/What) at the top of each candidate.
2. Choose this candidate's focus per candidate-generation (which segment/job/value-bet it commits to).
3. Author the Customer Profile section [A]: restate the chosen segment + ranked jobs/pains/gains.
4. Author the Value Map:
   a. Products & Services [B] — the offering bundle (expresses the What).
   b. Pain Relievers [B/C] — one per targeted ranked pain, citing the pain; prioritize severe+frequent.
   c. Gain Creators [B/C] — one per targeted ranked gain, citing the gain; required/expected first.
5. Demonstrate FIT [C] via fit-mapping: a reliever↔pain and creator↔gain map; name the fit type;
   list any top-ranked pain/gain you deliberately don't address and why.
6. State DIFFERENTIATION [D] vs the current alternative, expressed through the GC How.
7. Run the GC alignment lines [E]; drop or annotate any contradiction (never silently override — re-open/escalate).
8. Tag EVIDENCE / [ASSUMPTION] on every outcome claim [F].
9. Write candidate-{i}.md in the structure below. Repeat for all N candidates (made diverse via candidate-generation).
```

## Candidate artifact structure

```markdown
# VPC Candidate {i} — <segment> — <one-line value-bet>

## Binding upstream constraints
- GC Why: "…"  | GC How: "…"  | GC What: "…"

## Customer Profile (right side)        [A]
- Segment: <one segment>
- Jobs (ranked): …   Pains (ranked, severity×frequency): …   Gains (ranked): …

## Value Map (left side)                 [B]
- Products & Services: …
- Pain Relievers: <reliever> → relieves <ranked pain> [evidence/ASSUMPTION]
- Gain Creators: <creator> → creates <ranked gain> [evidence/ASSUMPTION]

## Fit                                   [C]
- Reliever↔Pain map; Creator↔Gain map; fit type reached; deliberately-unaddressed top items + why

## Differentiation                       [D]
- Why this beats the current alternative; how it expresses the GC How

## Golden-Circle alignment               [E]
- Products express What: …  | Differentiation expresses How: …  | Serves Why: …

## Evidence & open assumptions           [F]
- riskiest assumptions (→ Stage 3 MVP test candidates)
```

## Non-negotiable rules

- **Every pain reliever and gain creator cites the specific ranked profile item it addresses.** A reliever with no named pain is a feature looking for a problem. *(Source: Osterwalder, the Value Map mirrors the profile; [[fit-mapping]]; [[vpc-rubric]] `fit_quality`.)*
- **Relieve and create for the TOP-ranked items first.** Targeting trivial pains while the severe/frequent ones go unaddressed fails fit. State any top item you don't address and why. *(Source: [[jobs-pains-gains]] ranking; [[vpc-rubric]] `fit_quality`.)*
- **The whole value prop must serve the approved Golden Circle** — products express the What, differentiation expresses the How, the offer serves the Why. A contradiction is dropped or escalated, never smuggled through. *(Source: handover §3 principle 5; [[product-strategy-foundations]]; this is the rubric's hard `upstream_alignment` gate.)*
- **Author N genuinely diverse candidates** — don't ship three rewordings. *(Source: [[candidate-generation]]; handover §4.1.)*
- **Don't re-author the profile.** The Customer Profile comes from the brief ([[customer-profiling]] + [[jobs-pains-gains]]); restate it, don't invent new pains to make your relievers look good. *(Source: handover §4.1 — Creator builds the value side; profile is research output.)*
- **Flag assumptions explicitly.** Every claimed customer outcome is evidenced or marked [ASSUMPTION]; the riskiest become Stage 3 MVP test targets. *(Source: [[evidence-sourcing]]; [[vpc-rubric]] `evidence`.)*

## Anti-patterns

- **Feature dump as "products & services."** Listing features instead of an offering, with no link to a pain or gain. Every block element should enable a relief or a gain.
- **Relievers with no pain / creators with no gain.** The whole point of the Value Map is the *mapping*; an unmapped reliever is just a feature.
- **Relieving the easy pains.** Addressing the trivial, ignoring the extreme/daily pain that actually drives the buy.
- **Differentiation that's generic ("better, faster, cheaper").** It must be specific and expressed through the Golden Circle How.
- **Inventing customer pains to justify a feature.** The profile is fixed input; if your reliever has no real pain to relieve, drop the reliever — don't fabricate the pain.
- **N near-identical candidates.** Wastes the Reviewer's spread; diverge on a real axis (segment, top job, value-bet).

## Worked example

Run `acme`, candidate 1. Bound by GC Why *"small clinics deserve enterprise-grade scheduling"*, How *"radically simple, mobile-first"*, What *"a scheduling app."* Profile (from brief): solo-practitioner clinics; target pain = no-shows (extreme/daily); target gain = mobile schedule (required) + no-show prediction (desired).

- **Customer Profile [A]:** restated segment + ranked shortlist from the brief.
- **Value Map [B]:** Products & Services = "a mobile-first scheduling app for solo clinics" (expresses the What). Pain Relievers: "automated SMS reminders + waitlist auto-fill" → relieves *no-shows (extreme/daily)* [src: pilot cut no-shows 30%]; "one-tap conflict check" → relieves *double-booking (high/weekly)* [src: interviews]. Gain Creators: "today's schedule on your phone" → creates *mobile schedule (required)*; "no-show risk score per appointment" → creates *no-show prediction (desired)* [ASSUMPTION — model unbuilt, riskiest assumption].
- **Fit [C]:** reliever↔pain and creator↔gain mapped; both top pains and both top gains covered; deliberately *not* addressing the social "look modern" job in MVP (lower rank) — noted. Fit type: problem-solution fit claimed (product-market fit is Stage 3+).
- **Differentiation [D]:** beats the current alternative (paper + phone) on the top pain via automation a solo owner can run alone — that *is* the "radically simple, mobile-first" How.
- **GC alignment [E]:** product = the What; "runs solo, no back-office" differentiation = the How; relieving revenue-losing no-shows for small clinics = the Why. Aligned.
- **Evidence [F]:** riskiest assumption = the no-show prediction model works → flagged as the Stage 3 MVP test target.

Candidates 2 and 3 diverge (e.g. candidate 2 leads on the *emotional* "feel in control" job; candidate 3 targets group practices instead) per [[candidate-generation]]. All three are scored by the `vpc-reviewer` with [[vpc-rubric]].
