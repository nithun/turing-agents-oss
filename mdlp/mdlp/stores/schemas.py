"""Record schemas for the MDLP data layer.

Pure stdlib. Shared by every store backend (embedded and full tier) so that the
records moving across the ports are identical regardless of which database is wired.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class Beta:
    """A Beta posterior over a competence in [0, 1]."""
    alpha: float
    beta: float

    @property
    def mean(self) -> float:
        n = self.alpha + self.beta
        return self.alpha / n if n else 0.5

    @property
    def n_eff(self) -> float:
        return self.alpha + self.beta

    @property
    def var(self) -> float:
        a, b = self.alpha, self.beta
        n = a + b
        return (a * b) / (n * n * (n + 1.0)) if n else 0.0

    def as_dict(self) -> dict[str, float]:
        return {"alpha": self.alpha, "beta": self.beta}

    @staticmethod
    def from_dict(d: dict[str, float]) -> "Beta":
        return Beta(float(d["alpha"]), float(d["beta"]))


@dataclass
class Cell:
    """One competence cell: the dual (mastery/drift) posterior for a (skill, difficulty[, context])."""
    skill: str
    difficulty: str
    mastery: Beta
    drift: Beta
    context: Optional[str] = None
    n_eff: float = 0.0
    updated_ts: float = 0.0
    checkpoint_id: Optional[str] = None

    @property
    def key(self) -> str:
        return f"{self.skill}|{self.difficulty}|{self.context or ''}"


@dataclass
class Event:
    """An append-only event in the canonical truth log."""
    id: str
    ts: float
    type: str
    payload: dict[str, Any]
    actor: str = "mdlp"


@dataclass
class EvalResult:
    """The outcome of scoring a learner on a skill's items (held_out drives rewards/gates)."""
    id: str
    ts: float
    skill: str
    difficulty: str
    split: str                       # "public" | "held_out"
    n_pass: int
    n_total: int
    verifier: str
    item_ids: list[str] = field(default_factory=list)
    checkpoint_id: Optional[str] = None


@dataclass
class Lineage:
    """What data/parent produced a checkpoint — for reproducibility and rollback."""
    checkpoint_id: str
    parent: Optional[str] = None
    dataset_id: Optional[str] = None
    eval_run_id: Optional[str] = None


@dataclass
class Hit:
    """A vector-search result."""
    id: str
    score: float
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class Cluster:
    """A cluster of vectors (e.g. similar failures) used by the growth rule."""
    id: str
    member_ids: list[str]
    centroid: Optional[list[float]] = None


@dataclass
class Edge:
    """A prerequisite or transition edge in the pathway graph."""
    src: str
    dst: str
    kind: str = "prereq"             # "prereq" | "transition"
    weight: float = 1.0
    confidence: float = 1.0
    visits: int = 0
    value: float = 0.0


@dataclass
class SkillNode:
    """A skill in the graph. `pending_human` nodes are quarantined (no verifier yet)."""
    skill: str
    status: str = "live"             # "live" | "pending_human"
    suite_ref: Optional[str] = None


@dataclass
class CheckpointMeta:
    """A model-registry entry for the parameter axis (M2)."""
    ckpt_id: str
    base: Optional[str] = None
    adapter: Optional[str] = None
    dataset_id: Optional[str] = None
    metrics: dict[str, Any] = field(default_factory=dict)
    parent: Optional[str] = None
    stage: str = "probation"         # "probation" | "merged"
    created_ts: float = 0.0
