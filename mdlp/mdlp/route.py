"""route.py (B-026) — probabilistic DISPATCH routing.

Picks the agent most likely to succeed at a task — `A* = argmax_A P(success | task, A)` —
from REAL ingested competence (the board-outcome signal projected by `link_project`), not a
hand rule. Each candidate's competence posterior is THOMPSON-SAMPLED, so:
  * a strong track record is exploited (high posterior mean wins most draws), and
  * an agent with little/no history still gets explored (wide posterior / optimistic prior),
so weak-but-unproven teammates aren't starved and the estimates self-correct as outcomes
accrue. This is the live counterpart to `decision.py`: that policy picks what to PRACTICE
(learning gain); this picks WHO should do a task (success probability).

Honesty: this routes on the PUBLIC/descriptive signal (a task reaching Done = a pass). That
is real and gameable-but-useful for *selection*; it is NOT the held-out learning signal. The
dispatcher uses it to refine — not replace — the `squads.md` fit: it ranks the candidates that
already fit, and falls back to the rule when there's no competence signal yet.
"""
from __future__ import annotations

import random
from typing import Optional

from .adapters.agents import agent_skill
from .state import Posterior


def route(candidates: list[str], competence: dict[str, Posterior], *,
          rng: Optional[random.Random] = None, difficulty: str = "task") -> dict:
    """Rank `candidates` (agent names) by Thompson-sampled P(success) from `competence`
    (keyed by skill, as `project_competence` returns). Returns the pick + the full ranking
    with the evidence behind each score (so the decision is auditable, never a black box)."""
    rng = rng or random.Random(0)
    ranked = []
    for name in candidates:
        post = competence.get(agent_skill(name)) or competence.get(name)
        if post is None or post.n <= 0:
            score = rng.gauss(0.6, 0.3)          # optimistic prior -> explore an unproven agent
            ev = None
        else:
            score = rng.gauss(post.mean, max(post.se, 1e-6))   # Thompson over competence
            ev = {"mean": round(post.mean, 4), "se": round(post.se, 4), "n": round(post.n, 1)}
        ranked.append({"agent": name, "score": round(score, 4), "competence": ev})
    ranked.sort(key=lambda r: -r["score"])
    return {
        "pick": ranked[0]["agent"] if ranked else None,
        "basis": "mdlp-competence (Thompson over P(success), public signal)",
        "ranked": ranked,
    }
