"""Rebuild derived projection stores from the canonical TruthStore.

The truth store is the single source of truth; state / vector / graph are *projections*.
Replaying truth repopulates them — for disaster recovery, for migrating between backends
(point at fresh stores and replay), and to validate a projection against truth.

These rebuilds are intentionally backend-agnostic: they read through the TruthStore port
and write through the StateStore / GraphStore ports, so any tier works.
"""
from __future__ import annotations

import time
from typing import Callable, Optional

from . import ports
from .schemas import Beta, Cell, Edge, SkillNode


def rebuild_state(
    truth: ports.TruthStore,
    state: ports.StateStore,
    *,
    prior: tuple[float, float] = (1.0, 1.0),
    gamma_slow: float = 0.995,
    gamma_fast: float = 0.9,
    n_min: float = 2.0,
    split: str = "held_out",
) -> int:
    """Recompute the competence field by replaying eval results in timestamp order.

    Applies the same decayed Bayesian update the live loop uses (eq. 1), so the rebuilt
    posteriors match the online ones up to ordering. Returns the number of cells written.
    """
    a0, b0 = prior
    cells: dict[str, dict] = {}
    for r in sorted(truth.read_evals(split=split), key=lambda e: e.ts):
        key = f"{r.skill}|{r.difficulty}"
        c = cells.setdefault(
            key,
            {"ma": a0, "mb": b0, "da": a0, "db": b0, "skill": r.skill, "difficulty": r.difficulty, "ts": r.ts},
        )
        kp, kf = r.n_pass, r.n_total - r.n_pass
        c["ma"] = max(gamma_slow * c["ma"], a0) + kp
        c["mb"] = max(gamma_slow * c["mb"], b0) + kf
        c["da"] = gamma_fast * c["da"] + kp
        c["db"] = gamma_fast * c["db"] + kf
        # enforce n_min floor on the fast (drift) posterior
        if c["da"] + c["db"] < n_min:
            scale = n_min / (c["da"] + c["db"])
            c["da"] *= scale
            c["db"] *= scale
        c["ts"] = r.ts

    n = 0
    for c in cells.values():
        state.put(
            Cell(
                skill=c["skill"],
                difficulty=c["difficulty"],
                mastery=Beta(c["ma"], c["mb"]),
                drift=Beta(c["da"], c["db"]),
                n_eff=c["ma"] + c["mb"],
                updated_ts=c["ts"],
            )
        )
        n += 1
    return n


def rebuild_graph(truth: ports.TruthStore, graph: ports.GraphStore) -> int:
    """Replay skill/edge events back into the graph. Returns the number of skills added."""
    n = 0
    for ev in sorted(truth.read_events(), key=lambda e: e.ts):
        p = ev.payload
        if ev.type == "skill_added":
            prereqs = [Edge(src=s, dst=p["skill"], kind="prereq", weight=1.0, confidence=p.get("confidence", 1.0))
                       for s in p.get("prereqs", [])]
            graph.add_skill(SkillNode(skill=p["skill"], status=p.get("status", "live"), suite_ref=p.get("suite_ref")), prereqs)
            n += 1
        elif ev.type == "transition":
            graph.update_transition(p["src"], p["dst"], float(p.get("reward", 0.0)))
    return n


def rebuild_vectors(
    truth: ports.TruthStore,
    vector: ports.VectorStore,
    embed: Callable[[str], list[float]],
) -> int:
    """Re-embed skills/lessons/failures recorded in truth. Caller supplies the embedder."""
    n = 0
    for ev in truth.read_events():
        if ev.type in ("skill_added", "lesson_added", "failure"):
            text = ev.payload.get("text") or ev.payload.get("skill", "")
            if not text:
                continue
            vector.upsert(ev.id, embed(text), {"kind": ev.type, **ev.payload})
            n += 1
    return n


def rebuild_all(
    truth: ports.TruthStore,
    stores,
    *,
    embed: Optional[Callable[[str], list[float]]] = None,
) -> dict[str, int]:
    """Rebuild every projection from truth. ``embed`` is required to rebuild vectors."""
    out = {
        "state": rebuild_state(truth, stores.state),
        "graph": rebuild_graph(truth, stores.graph),
    }
    if embed is not None:
        out["vectors"] = rebuild_vectors(truth, stores.vector, embed)
    # Every projection was just rebuilt, so every cached projection is stale. This used to
    # call invalidate(f"rebuild@{ts}") — a checkpoint id that is never registered, which the
    # Redis tier correctly treats as a no-op, leaving full-tier stale projections readable
    # after a rebuild. flush_all() is the unconditional signal this actually needs.
    stores.cache.flush_all()
    return out
