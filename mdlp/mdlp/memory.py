"""memory.py (B4) — the SkillLibrary: propose / validate / retrieve, with two
anti-gaming rules from the red-team (ALGORITHM-v0.2 §5.2):

  * held-out-clean retrieval — retrieved context NEVER contains held-out items
    (else the verifier is testing on what it studied, RC-2).
  * counterfactual credit — a context item's rerank weight grows by its MARGINAL
    (leave-one-out) lift, not by passive co-occurrence; weights L1-decay so items
    that ride along without helping fade out (RC-1).

A draft is kept only if HELD-OUT competence improves significantly — never public.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from .state import Posterior, significant


@dataclass
class Context:
    id: str
    skill: str
    payload: Any = None


@dataclass
class SkillDraft:
    id: str
    skill: str
    payload: Any = None
    item_ids: list[str] = field(default_factory=list)   # provenance (to keep held-out out)


class SkillLibrary:
    def __init__(self, *, vector=None, l1_decay: float = 0.02):
        self.vector = vector
        self.l1_decay = l1_decay
        self._skills: dict[str, Context] = {}
        self._weights: dict[str, float] = {}
        self._held_out: set[str] = set()

    def mark_held_out(self, item_ids) -> None:
        """Quarantine these ids — they can never be returned into context."""
        self._held_out |= set(item_ids)

    def propose(self, *, skill: str, payload: Any = None,
                item_ids: Optional[list[str]] = None, id: Optional[str] = None) -> SkillDraft:
        sid = id or f"{skill}:{len(self._skills) + 1}"
        return SkillDraft(id=sid, skill=skill, payload=payload, item_ids=list(item_ids or []))

    def validate(self, draft: SkillDraft, *, before: Posterior, after: Posterior,
                 margin: float = 0.0) -> bool:
        """Keep the draft IFF held-out competence improved significantly."""
        delta = after.mean - before.mean
        se = max(before.se, after.se)
        keep = significant(delta, se, margin=margin)
        if keep:
            self._skills[draft.id] = Context(id=draft.id, skill=draft.skill, payload=draft.payload)
            self._weights.setdefault(draft.id, 1.0)
        return keep

    def add(self, ctx: Context, *, weight: float = 1.0) -> None:
        """Insert a context directly (used by ablations that skip the validation gate)."""
        self._skills[ctx.id] = ctx
        self._weights.setdefault(ctx.id, weight)

    def retrieve(self, skill: str, *, k: int = 5) -> list[Context]:
        """recall (skill-matched / ANN) -> rerank by weight -> top-k, HELD-OUT excluded."""
        cands = [c for c in self._skills.values()
                 if c.skill == skill and c.id not in self._held_out]
        cands.sort(key=lambda c: -self._weights.get(c.id, 1.0))
        return cands[:k]

    def credit(self, item_lifts: dict[str, float]) -> None:
        """Counterfactual (leave-one-out) credit, then L1 decay. `item_lifts[id]` is the
        marginal lift of having that item in context (caller computes it via dropout)."""
        for cid, lift in item_lifts.items():
            self._weights[cid] = self._weights.get(cid, 1.0) + lift
        for cid in list(self._weights):
            self._weights[cid] *= (1.0 - self.l1_decay)

    def weight(self, id: str) -> float:
        return self._weights.get(id, 1.0)

    def retire(self, id: str) -> None:
        self._skills.pop(id, None)
        self._weights.pop(id, None)

    def __len__(self) -> int:
        return len(self._skills)
