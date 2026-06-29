"""pgvector adapter for the MDLP :class:`~mdlp.stores.ports.VectorStore` port.

Backs the vector role (embeddings; ANN recall; failure clustering) with **PostgreSQL +
the `pgvector` extension** instead of a separate Qdrant server — so a deployment that
already runs Postgres for the truth role gets semantic recall with no extra service
(and no Docker-only dependency). It implements the exact ``VectorStore`` protocol, so it
is swappable for the embedded / Qdrant backends with no algorithm changes.

Design notes:
  * Connection is a ``postgresql://...`` (or ``pgvector://...``) DSN — typically the SAME
    database as the truth store; vectors live in their own table, so the roles don't clash.
  * No extra Python dependency: vectors are sent/received as pgvector text literals
    (``'[0.1,0.2,...]'``) cast with ``::vector`` — psycopg is the only requirement.
  * ``Hit.score`` is cosine SIMILARITY (``1 - (embedding <=> q)``), matching the embedded
    and Qdrant backends. Clustering is the same single-linkage-over-cosine-distance pass as
    the embedded store, so results are backend-identical.
  * The vector dimension is fixed at table-creation time (``options['dim']``, default 384);
    an existing table is never recreated.

``psycopg`` is imported at module top level, so a missing dependency fails loudly with
``ImportError`` at import time (by design).
"""
from __future__ import annotations

from typing import Optional

import psycopg
from psycopg.types.json import Jsonb

from ..config import RoleConfig
from ..schemas import Cluster, Hit


def _vec_literal(vec: list[float]) -> str:
    """Format a vector as a pgvector text literal: ``[0.1,0.2,...]``."""
    return "[" + ",".join(repr(float(x)) for x in vec) + "]"


def _parse_vec(text: str) -> list[float]:
    """Parse pgvector's text output (``[0.1,0.2,...]``) back to a list of floats."""
    return [float(x) for x in text.strip().lstrip("[").rstrip("]").split(",") if x.strip()]


def _cosine_sim(a: list[float], b: list[float]) -> float:
    """Cosine similarity in plain Python (clustering math; no numpy)."""
    dot = na = nb = 0.0
    for x, y in zip(a, b):
        dot += x * y
        na += x * x
        nb += y * y
    if na <= 0.0 or nb <= 0.0:
        return 0.0
    return dot / ((na ** 0.5) * (nb ** 0.5))


class PgVectorStore:
    """``VectorStore`` backed by PostgreSQL + pgvector.

    ``cfg.dsn`` is a ``postgresql://...`` / ``pgvector://...`` URL (a ``pgvector://`` scheme
    is normalized to ``postgresql://`` for psycopg). ``cfg.options``:
      * ``table`` -> table name (default ``"mdlp_vectors"``)
      * ``dim``   -> vector dimension, fixed at creation (default ``384``)
    Distance is COSINE. The extension + table are created idempotently.
    """

    def __init__(self, cfg: RoleConfig) -> None:
        dsn = cfg.dsn or "postgresql://localhost/mdlp"
        if dsn.startswith("pgvector://"):
            dsn = "postgresql://" + dsn[len("pgvector://"):]
        options = cfg.options or {}
        self._table: str = options.get("table", "mdlp_vectors")
        self._dim: int = int(options.get("dim", 384))
        self._conn = psycopg.connect(dsn, autocommit=True, connect_timeout=5)   # bounded: never hang the hot path
        with self._conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
            cur.execute(
                f"CREATE TABLE IF NOT EXISTS {self._table} ("
                "  id        TEXT PRIMARY KEY,"
                f" embedding vector({self._dim}),"
                "  meta      JSONB NOT NULL,"
                "  kind      TEXT"
                ")"
            )
            cur.execute(
                f"CREATE INDEX IF NOT EXISTS {self._table}_kind_idx ON {self._table} (kind)"
            )

    def upsert(self, id: str, vec: list[float], meta: dict) -> None:
        """Insert or replace the row for ``id`` (last-write-wins), matching the other backends."""
        payload = dict(meta or {})
        with self._conn.cursor() as cur:
            cur.execute(
                f"INSERT INTO {self._table} (id, embedding, meta, kind) "
                "VALUES (%s, %s::vector, %s, %s) "
                "ON CONFLICT (id) DO UPDATE SET "
                "embedding = EXCLUDED.embedding, meta = EXCLUDED.meta, kind = EXCLUDED.kind",
                (id, _vec_literal(vec), Jsonb(payload), payload.get("kind")),
            )

    def query(self, vec: list[float], k: int, *, kind: Optional[str] = None) -> list[Hit]:
        """Return the ``k`` nearest rows to ``vec`` as ``Hit(id, score, meta)``, where
        ``score`` is cosine SIMILARITY. Filters by ``meta['kind']`` when ``kind`` is given."""
        lit = _vec_literal(vec)
        where = "WHERE kind = %s" if kind is not None else ""
        # param order matches the two %s::vector placeholders + optional kind + limit
        params = [lit] + ([kind] if kind is not None else []) + [lit, k]
        with self._conn.cursor() as cur:
            cur.execute(
                f"SELECT id, 1 - (embedding <=> %s::vector) AS score, meta "
                f"FROM {self._table} {where} "
                f"ORDER BY embedding <=> %s::vector LIMIT %s",
                params,
            )
            rows = cur.fetchall()
        return [Hit(id=r[0], score=float(r[1]), meta=dict(r[2] or {})) for r in rows]

    def cluster(self, ids: list[str], *, threshold: float = 0.2) -> list[Cluster]:
        """Single-linkage clustering over cosine distance — identical to the embedded
        backend (union-find; ``1 - cos <= threshold`` links two ids)."""
        vecs = self._fetch_vectors(ids)
        parent = {i: i for i in ids}

        def find(x: str) -> str:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                if a in vecs and b in vecs and 1.0 - _cosine_sim(vecs[a], vecs[b]) <= threshold:
                    parent[find(a)] = find(b)
        groups: dict[str, list[str]] = {}
        for i in ids:
            groups.setdefault(find(i), []).append(i)
        return [Cluster(id=f"cl-{n}", member_ids=members, centroid=self._mean([vecs[m] for m in members if m in vecs]))
                for n, members in enumerate(groups.values())]

    def _fetch_vectors(self, ids: list[str]) -> dict[str, list[float]]:
        if not ids:
            return {}
        with self._conn.cursor() as cur:
            cur.execute(
                f"SELECT id, embedding::text FROM {self._table} WHERE id = ANY(%s)", (list(ids),)
            )
            return {r[0]: _parse_vec(r[1]) for r in cur.fetchall() if r[1] is not None}

    @staticmethod
    def _mean(vecs: list[list[float]]) -> Optional[list[float]]:
        if not vecs:
            return None
        dim = len(vecs[0])
        acc = [0.0] * dim
        for v in vecs:
            for j in range(dim):
                acc[j] += v[j]
        n = float(len(vecs))
        return [c / n for c in acc]

    def delete(self, id: str) -> None:
        """Delete the row for ``id`` (no-op if absent)."""
        with self._conn.cursor() as cur:
            cur.execute(f"DELETE FROM {self._table} WHERE id = %s", (id,))

    def close(self) -> None:
        """Close the underlying connection."""
        try:
            self._conn.close()
        except Exception:
            pass
