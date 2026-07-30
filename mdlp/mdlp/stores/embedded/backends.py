"""Embedded (M0) store tier — zero external services, pure standard library.

The full tier (``mdlp/stores/full/``) needs Postgres/Mongo/Qdrant/Neo4j/Redis/S3.
The embedded tier here implements the same six ports with only the stdlib (SQLite +
in-process structures + the local filesystem), so ``mdlp`` runs with **no infra** —
required for Milestone 0 (prove the loop measures truth before scaling). Adopt a
heavy backend one role at a time later via config; the algorithm never notices.

  truth    -> SQLite (append-only event log, evals, lineage)
  state    -> SQLite + JSON column (the growing competence field)
  vector   -> in-process brute-force cosine (recall + failure clustering)
  graph    -> in-process dict DiGraph (skills, prereq/transition edges, tree values)
  cache    -> in-process dict + TTL (the hot 'act fast' layer)
  artifact -> local filesystem + JSON registry (checkpoints/datasets, M2)
"""
from __future__ import annotations

import json
import math
import os
import sqlite3
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Iterator, Optional

from ..schemas import (
    Beta,
    Cell,
    CheckpointMeta,
    Cluster,
    Edge,
    Event,
    EvalResult,
    Hit,
    Lineage,
    SkillNode,
)


def _path(cfg, default: str = ":memory:") -> str:
    if cfg is None:
        return default
    opts = getattr(cfg, "options", {}) or {}
    if opts.get("path"):
        return str(opts["path"])
    dsn = getattr(cfg, "dsn", "") or ""
    # a bare backend name ("embedded"/"sqlite") is not a path
    if dsn and "://" not in dsn and dsn not in ("embedded", "sqlite", "local"):
        return dsn
    return default


# --- truth: SQLite ----------------------------------------------------------

class SqliteTruthStore:
    """Canonical, append-only log. Every other store is a projection of this."""

    def __init__(self, cfg=None):
        self._db = sqlite3.connect(_path(cfg), check_same_thread=False)
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS events(
                id TEXT PRIMARY KEY, ts REAL, type TEXT, payload TEXT, actor TEXT);
            CREATE TABLE IF NOT EXISTS evals(
                id TEXT PRIMARY KEY, ts REAL, skill TEXT, difficulty TEXT, split TEXT,
                n_pass INTEGER, n_total INTEGER, verifier TEXT, item_ids TEXT, checkpoint_id TEXT);
            CREATE TABLE IF NOT EXISTS lineage(
                checkpoint_id TEXT PRIMARY KEY, parent TEXT, dataset_id TEXT, eval_run_id TEXT);
            """
        )
        self._db.commit()

    def append_event(self, ev: Event) -> str:
        eid = ev.id or uuid.uuid4().hex
        self._db.execute("INSERT OR REPLACE INTO events VALUES(?,?,?,?,?)",
                         (eid, ev.ts, ev.type, json.dumps(ev.payload), ev.actor))
        self._db.commit()
        return eid

    def record_eval(self, r: EvalResult, lineage: Optional[Lineage] = None) -> str:
        rid = r.id or uuid.uuid4().hex
        self._db.execute("INSERT OR REPLACE INTO evals VALUES(?,?,?,?,?,?,?,?,?,?)",
                         (rid, r.ts, r.skill, r.difficulty, r.split, r.n_pass, r.n_total,
                          r.verifier, json.dumps(r.item_ids), r.checkpoint_id))
        if lineage is not None:
            self._db.execute("INSERT OR REPLACE INTO lineage VALUES(?,?,?,?)",
                             (lineage.checkpoint_id, lineage.parent, lineage.dataset_id,
                              lineage.eval_run_id))
        self._db.commit()
        return rid

    def read_events(self, *, type: Optional[str] = None,
                    since: Optional[float] = None) -> Iterator[Event]:
        q, args = "SELECT id,ts,type,payload,actor FROM events", []
        cond = []
        if type is not None:
            cond.append("type=?"); args.append(type)
        if since is not None:
            cond.append("ts>=?"); args.append(since)
        if cond:
            q += " WHERE " + " AND ".join(cond)
        q += " ORDER BY ts, rowid"
        for row in self._db.execute(q, args).fetchall():
            yield Event(id=row[0], ts=row[1], type=row[2], payload=json.loads(row[3]), actor=row[4])

    def read_evals(self, *, skill: Optional[str] = None,
                   split: Optional[str] = None) -> Iterator[EvalResult]:
        q = ("SELECT id,ts,skill,difficulty,split,n_pass,n_total,verifier,item_ids,checkpoint_id "
             "FROM evals")
        cond, args = [], []
        if skill is not None:
            cond.append("skill=?"); args.append(skill)
        if split is not None:
            cond.append("split=?"); args.append(split)
        if cond:
            q += " WHERE " + " AND ".join(cond)
        q += " ORDER BY ts, rowid"
        for row in self._db.execute(q, args).fetchall():
            yield EvalResult(id=row[0], ts=row[1], skill=row[2], difficulty=row[3], split=row[4],
                             n_pass=row[5], n_total=row[6], verifier=row[7],
                             item_ids=json.loads(row[8]), checkpoint_id=row[9])

    def lineage(self, checkpoint_id: str) -> Optional[Lineage]:
        row = self._db.execute(
            "SELECT checkpoint_id,parent,dataset_id,eval_run_id FROM lineage WHERE checkpoint_id=?",
            (checkpoint_id,)).fetchone()
        return Lineage(*row) if row else None

    def close(self) -> None:
        self._db.close()


# --- state: SQLite + JSON ---------------------------------------------------

class SqliteStateStore:
    """The growing competence field — one JSON row per (skill,difficulty,context) cell."""

    def __init__(self, cfg=None):
        self._db = sqlite3.connect(_path(cfg), check_same_thread=False)
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS cells(
                key TEXT PRIMARY KEY, skill TEXT, difficulty TEXT, context TEXT, data TEXT);
            CREATE TABLE IF NOT EXISTS snapshots(
                checkpoint_id TEXT, key TEXT, data TEXT, PRIMARY KEY(checkpoint_id, key));
            """
        )
        self._db.commit()

    @staticmethod
    def _dump(cell: Cell) -> str:
        return json.dumps({"mastery": cell.mastery.as_dict(), "drift": cell.drift.as_dict(),
                           "n_eff": cell.n_eff, "updated_ts": cell.updated_ts,
                           "checkpoint_id": cell.checkpoint_id})

    @staticmethod
    def _load(skill, difficulty, context, data: str) -> Cell:
        d = json.loads(data)
        return Cell(skill=skill, difficulty=difficulty, context=context or None,
                    mastery=Beta.from_dict(d["mastery"]), drift=Beta.from_dict(d["drift"]),
                    n_eff=d.get("n_eff", 0.0), updated_ts=d.get("updated_ts", 0.0),
                    checkpoint_id=d.get("checkpoint_id"))

    def get(self, skill: str, difficulty: str, context: Optional[str] = None) -> Optional[Cell]:
        key = f"{skill}|{difficulty}|{context or ''}"
        row = self._db.execute(
            "SELECT skill,difficulty,context,data FROM cells WHERE key=?", (key,)).fetchone()
        return self._load(row[0], row[1], row[2], row[3]) if row else None

    def put(self, cell: Cell) -> None:
        self._db.execute("INSERT OR REPLACE INTO cells VALUES(?,?,?,?,?)",
                         (cell.key, cell.skill, cell.difficulty, cell.context or "", self._dump(cell)))
        self._db.commit()

    def cells(self, *, skill: Optional[str] = None) -> Iterator[Cell]:
        if skill is None:
            rows = self._db.execute("SELECT skill,difficulty,context,data FROM cells").fetchall()
        else:
            rows = self._db.execute(
                "SELECT skill,difficulty,context,data FROM cells WHERE skill=?", (skill,)).fetchall()
        for row in rows:
            yield self._load(row[0], row[1], row[2], row[3])

    def snapshot(self, checkpoint_id: str) -> None:
        for row in self._db.execute("SELECT key,data FROM cells").fetchall():
            self._db.execute("INSERT OR REPLACE INTO snapshots VALUES(?,?,?)",
                             (checkpoint_id, row[0], row[1]))
        self._db.commit()

    def close(self) -> None:
        self._db.close()


# --- vector: in-process brute force -----------------------------------------

def _cosine(a, b) -> float:
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class LocalVectorStore:
    """Brute-force cosine recall + single-linkage failure clustering (no numpy)."""

    def __init__(self, cfg=None):
        self._items: dict[str, tuple[list[float], dict, Optional[str]]] = {}

    def upsert(self, id: str, vec: list[float], meta: dict[str, Any]) -> None:
        self._items[id] = (list(vec), dict(meta), meta.get("kind"))

    def query(self, vec: list[float], k: int, *, kind: Optional[str] = None) -> list[Hit]:
        hits = [Hit(id=i, score=_cosine(vec, v), meta=m)
                for i, (v, m, kd) in self._items.items() if kind is None or kd == kind]
        hits.sort(key=lambda h: -h.score)
        return hits[:k]

    def cluster(self, ids: list[str], *, threshold: float = 0.2) -> list[Cluster]:
        # single-linkage union-find over cosine DISTANCE (1 - cos) <= threshold
        parent = {i: i for i in ids}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                if a in self._items and b in self._items:
                    if 1.0 - _cosine(self._items[a][0], self._items[b][0]) <= threshold:
                        parent[find(a)] = find(b)
        groups: dict[str, list[str]] = {}
        for i in ids:
            groups.setdefault(find(i), []).append(i)
        return [Cluster(id=f"cl-{n}", member_ids=members)
                for n, members in enumerate(groups.values())]

    def delete(self, id: str) -> None:
        self._items.pop(id, None)

    def close(self) -> None:
        self._items.clear()


# --- graph: in-process DiGraph ----------------------------------------------

class LocalGraphStore:
    """Skills + prereq/transition edges + MCTS tree values (incremental means)."""

    def __init__(self, cfg=None):
        self._nodes: dict[str, SkillNode] = {}
        self._edges: dict[tuple[str, str, str], Edge] = {}     # (src,dst,kind) -> Edge
        self._tree: dict[str, tuple[int, float]] = {}          # node -> (visits, value)

    def add_skill(self, node: SkillNode, prereqs: list[Edge]) -> None:
        self._nodes[node.skill] = node
        for e in prereqs:
            self._edges[(e.src, e.dst, e.kind)] = e

    def get_skill(self, skill: str) -> Optional[SkillNode]:
        return self._nodes.get(skill)

    def prereqs(self, skill: str) -> list[Edge]:
        return [e for (s, d, k), e in self._edges.items() if d == skill and k == "prereq"]

    def reach_weight(self, skill: str, p_mastered: Callable[[str], float]) -> float:
        w = 1.0
        for e in self.prereqs(skill):          # empty product == 1.0 (a root skill is reachable)
            w *= max(0.0, min(1.0, p_mastered(e.src))) * e.weight
        return w

    def update_transition(self, src: str, dst: str, reward: float) -> None:
        key = (src, dst, "transition")
        e = self._edges.get(key) or Edge(src=src, dst=dst, kind="transition")
        e.visits += 1
        e.value += (reward - e.value) / e.visits
        self._edges[key] = e

    def tree_backup(self, node: str, reward: float, *, gamma: float = 1.0) -> None:
        visits, value = self._tree.get(node, (0, 0.0))
        visits += 1
        value = gamma * value + (reward - gamma * value) / visits   # discounted (RC-6)
        self._tree[node] = (visits, value)

    def tree_value(self, node: str) -> float:
        return self._tree.get(node, (0, 0.0))[1]

    def close(self) -> None:
        self._nodes.clear(); self._edges.clear(); self._tree.clear()


# --- cache: in-process dict + TTL -------------------------------------------

class InProcCacheStore:
    """Hot 'act fast' layer. invalidate() drops the whole field on a new checkpoint —
    safe because the cache is fully rebuildable from truth (a conservative superset
    of 'drop entries stamped with a superseded checkpoint')."""

    def __init__(self, cfg=None):
        self._d: dict[str, tuple[Any, Optional[float]]] = {}

    def get(self, key: str) -> Any:
        v = self._d.get(key)
        if v is None:
            return None
        value, expire = v
        if expire is not None and time.time() > expire:
            self._d.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any, *, ttl: Optional[int] = None) -> None:
        self._d[key] = (value, (time.time() + ttl) if ttl else None)

    def delete(self, key: str) -> None:
        self._d.pop(key, None)

    def invalidate(self, checkpoint_id: str) -> None:
        # This tier keeps no per-checkpoint index, so the only sound over-approximation of
        # "drop the superseded entries" is to drop all of them. Deliberately conservative:
        # over-invalidating costs a recompute, under-invalidating serves stale competence.
        self._d.clear()

    def flush_all(self) -> None:
        self._d.clear()

    def close(self) -> None:
        self._d.clear()


# --- artifact: local filesystem + JSON registry -----------------------------

class FsArtifactStore:
    """Checkpoints + datasets on the local FS, with a JSON registry (M2; M0 stub)."""

    def __init__(self, cfg=None):
        opts = getattr(cfg, "options", {}) or {}
        root = opts.get("root") or (getattr(cfg, "dsn", "") if cfg else "")
        if not root or "://" in root or root in ("embedded", "fs", "local"):
            root = tempfile.mkdtemp(prefix="mdlp-art-")
        self.root = Path(root)
        (self.root / "ckpts").mkdir(parents=True, exist_ok=True)
        (self.root / "datasets").mkdir(parents=True, exist_ok=True)
        self._reg = self.root / "registry.json"

    def put_checkpoint(self, ckpt_id: str, data: bytes) -> str:
        p = self.root / "ckpts" / f"{ckpt_id}.bin"
        p.write_bytes(data)
        return str(p)

    def get_checkpoint(self, ckpt_id: str) -> bytes:
        return (self.root / "ckpts" / f"{ckpt_id}.bin").read_bytes()

    def put_dataset(self, dataset_id: str, data: bytes) -> str:
        p = self.root / "datasets" / f"{dataset_id}.bin"
        p.write_bytes(data)
        return str(p)

    def _read_reg(self) -> list[dict]:
        if self._reg.exists():
            try:
                return json.loads(self._reg.read_text())
            except ValueError:
                return []
        return []

    def register(self, meta: CheckpointMeta) -> None:
        reg = [m for m in self._read_reg() if m.get("ckpt_id") != meta.ckpt_id]
        reg.append({"ckpt_id": meta.ckpt_id, "base": meta.base, "adapter": meta.adapter,
                    "dataset_id": meta.dataset_id, "metrics": meta.metrics, "parent": meta.parent,
                    "stage": meta.stage, "created_ts": meta.created_ts})
        self._reg.write_text(json.dumps(reg))

    def registry(self) -> Iterator[CheckpointMeta]:
        for m in self._read_reg():
            yield CheckpointMeta(ckpt_id=m["ckpt_id"], base=m.get("base"), adapter=m.get("adapter"),
                                 dataset_id=m.get("dataset_id"), metrics=m.get("metrics", {}),
                                 parent=m.get("parent"), stage=m.get("stage", "probation"),
                                 created_ts=m.get("created_ts", 0.0))

    def gc(self, keep: int = 10) -> None:
        reg = sorted(self._read_reg(), key=lambda m: m.get("created_ts", 0.0), reverse=True)
        for m in reg[keep:]:
            f = self.root / "ckpts" / f"{m['ckpt_id']}.bin"
            if f.exists():
                f.unlink()
        self._reg.write_text(json.dumps(reg[:keep]))

    def close(self) -> None:
        pass
