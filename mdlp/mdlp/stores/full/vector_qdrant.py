"""Qdrant adapter for the MDLP :class:`~mdlp.stores.ports.VectorStore` port.

Wires the hot vector role (embeddings; ANN recall; failure clustering) to a Qdrant
server via ``qdrant-client``. The class implements the exact ``VectorStore`` protocol
so it is swappable for the embedded backend with no algorithm changes.

Design notes:
  * Qdrant point ids must be ``int`` or ``UUID``. MDLP uses arbitrary *string* ids, so
    each string id is mapped to a deterministic UUIDv5 (stable across processes) and the
    original string is stored in the payload under ``"ext_id"``. Results are translated
    back so every ``Hit.id`` / ``Cluster.member_id`` is the ORIGINAL string id.
  * The collection is created on first use only if it is absent — an existing collection
    is never recreated, so reconnecting never wipes data.
  * Cosine math (for clustering) is implemented in plain Python; no numpy dependency.

Importing this module requires ``qdrant-client`` to be installed; a missing dependency
surfaces as an ``ImportError`` at import time (by design — the import is top-level).
"""
from __future__ import annotations

import uuid
from typing import Optional

from qdrant_client import QdrantClient
from qdrant_client import models as qmodels

from ..config import RoleConfig
from ..schemas import Cluster, Hit

# Fixed namespace so the string -> UUID mapping is stable across processes/runs.
_NAMESPACE = uuid.UUID("6f9619ff-8b86-d011-b42d-00cf4fc964ff")


def _point_uuid(ext_id: str) -> str:
    """Deterministically map an arbitrary string id to a Qdrant-legal UUID string."""
    return str(uuid.uuid5(_NAMESPACE, ext_id))


def _cosine_sim(a: list[float], b: list[float]) -> float:
    """Cosine similarity of two equal-length vectors, in plain Python (no numpy)."""
    dot = 0.0
    na = 0.0
    nb = 0.0
    for x, y in zip(a, b):
        dot += x * y
        na += x * x
        nb += y * y
    if na <= 0.0 or nb <= 0.0:
        return 0.0
    return dot / ((na ** 0.5) * (nb ** 0.5))


class QdrantVectorStore:
    """``VectorStore`` backed by a Qdrant server (``qdrant-client``).

    Connection comes from ``cfg.dsn`` (``"qdrant://host:port"``); collection name,
    vector dimension and (implicitly cosine) distance come from ``cfg.options``.
    """

    def __init__(self, cfg: RoleConfig) -> None:
        """Open a Qdrant client and ensure the target collection exists.

        ``cfg.dsn`` is parsed as ``qdrant://host:port`` (defaults: ``localhost:6333``).
        ``cfg.options``:
          * ``collection`` -> collection name (default ``"mdlp_vectors"``)
          * ``dim``        -> vector size (default ``384``)
        Distance is always COSINE. The collection is created only if absent; an existing
        collection is left untouched (never recreated / wiped).
        """
        host, port = self._parse_dsn(cfg.dsn)
        options = cfg.options or {}
        self._collection: str = options.get("collection", "mdlp_vectors")
        self._dim: int = int(options.get("dim", 384))

        self._client = QdrantClient(host=host, port=port)
        self._ensure_collection()

    @staticmethod
    def _parse_dsn(dsn: str) -> tuple[str, int]:
        """Parse ``qdrant://host:port`` -> ``(host, port)`` with localhost:6333 defaults."""
        host = "localhost"
        port = 6333
        if dsn:
            rest = dsn.split("://", 1)[1] if "://" in dsn else dsn
            rest = rest.strip("/")
            if rest:
                if ":" in rest:
                    host_part, port_part = rest.rsplit(":", 1)
                    host = host_part or host
                    if port_part:
                        port = int(port_part)
                else:
                    host = rest
        return host, port

    def _ensure_collection(self) -> None:
        """Create the collection with COSINE distance only if it does not already exist."""
        if not self._client.collection_exists(self._collection):
            self._client.create_collection(
                collection_name=self._collection,
                vectors_config=qmodels.VectorParams(
                    size=self._dim,
                    distance=qmodels.Distance.COSINE,
                ),
            )

    def upsert(self, id: str, vec: list[float], meta: dict) -> None:
        """Insert or replace the point for string ``id`` with vector ``vec`` and payload ``meta``.

        The original string id is preserved in the payload under ``"ext_id"`` (the Qdrant
        point id itself is the deterministic UUID derived from ``id``).
        """
        payload = dict(meta or {})
        payload["ext_id"] = id
        self._client.upsert(
            collection_name=self._collection,
            points=[
                qmodels.PointStruct(
                    id=_point_uuid(id),
                    vector=list(vec),
                    payload=payload,
                )
            ],
        )

    def query(self, vec: list[float], k: int, *, kind: Optional[str] = None) -> list[Hit]:
        """Return the ``k`` nearest points to ``vec`` as ``Hit(id, score, meta)``.

        When ``kind`` is given, results are filtered to payloads whose ``"kind"`` field
        equals it. Each ``Hit.id`` is translated back to the ORIGINAL string id (from the
        payload's ``"ext_id"``); ``Hit.meta`` excludes the internal ``"ext_id"`` key.
        """
        query_filter: Optional[qmodels.Filter] = None
        if kind is not None:
            query_filter = qmodels.Filter(
                must=[
                    qmodels.FieldCondition(
                        key="kind",
                        match=qmodels.MatchValue(value=kind),
                    )
                ]
            )

        results = self._client.query_points(
            collection_name=self._collection,
            query=list(vec),
            limit=k,
            query_filter=query_filter,
            with_payload=True,
            with_vectors=False,
        ).points

        hits: list[Hit] = []
        for point in results:
            payload = dict(point.payload or {})
            ext_id = payload.pop("ext_id", None)
            hits.append(
                Hit(
                    id=ext_id if ext_id is not None else str(point.id),
                    score=float(point.score),
                    meta=payload,
                )
            )
        return hits

    def cluster(self, ids: list[str], *, threshold: float = 0.2) -> list[Cluster]:
        """Greedy single-pass clustering of the given points by cosine distance.

        Fetches each id's stored vector, then walks the ids once: an item joins an
        existing cluster if its cosine distance to that cluster's seed is ``< threshold``
        (equivalently cosine similarity ``> 1 - threshold``); otherwise it opens a new
        cluster. Each returned ``Cluster`` carries the ORIGINAL string ``member_ids`` and a
        ``centroid`` equal to the mean of its member vectors. Ids with no stored vector are
        skipped.
        """
        vectors = self._fetch_vectors(ids)

        # Preserve caller order, keep only ids we actually retrieved a vector for.
        ordered = [(i, vectors[i]) for i in ids if i in vectors]

        seeds: list[list[float]] = []          # one representative vector per cluster
        members: list[list[str]] = []          # member ext_ids per cluster
        member_vecs: list[list[list[float]]] = []  # member vectors per cluster (for centroid)

        for ext_id, vec in ordered:
            placed = False
            for idx, seed in enumerate(seeds):
                if (1.0 - _cosine_sim(vec, seed)) < threshold:
                    members[idx].append(ext_id)
                    member_vecs[idx].append(vec)
                    placed = True
                    break
            if not placed:
                seeds.append(vec)
                members.append([ext_id])
                member_vecs.append([vec])

        clusters: list[Cluster] = []
        for idx, member_ids in enumerate(members):
            clusters.append(
                Cluster(
                    id=f"c{idx}",
                    member_ids=member_ids,
                    centroid=self._mean(member_vecs[idx]),
                )
            )
        return clusters

    def _fetch_vectors(self, ids: list[str]) -> dict[str, list[float]]:
        """Retrieve stored vectors for the given string ids, keyed by ORIGINAL string id."""
        if not ids:
            return {}
        point_ids = [_point_uuid(i) for i in ids]
        records = self._client.retrieve(
            collection_name=self._collection,
            ids=point_ids,
            with_vectors=True,
            with_payload=True,
        )
        out: dict[str, list[float]] = {}
        for rec in records:
            payload = rec.payload or {}
            ext_id = payload.get("ext_id")
            if ext_id is None:
                continue
            vector = rec.vector
            if isinstance(vector, dict):  # named-vector configs; take the first
                vector = next(iter(vector.values()), None)
            if vector is None:
                continue
            out[ext_id] = [float(x) for x in vector]
        return out

    @staticmethod
    def _mean(vecs: list[list[float]]) -> Optional[list[float]]:
        """Component-wise mean of a list of equal-length vectors (None if empty)."""
        if not vecs:
            return None
        dim = len(vecs[0])
        acc = [0.0] * dim
        for vec in vecs:
            for j in range(dim):
                acc[j] += vec[j]
        n = float(len(vecs))
        return [c / n for c in acc]

    def delete(self, id: str) -> None:
        """Delete the point corresponding to string ``id`` (no-op if it is absent)."""
        self._client.delete(
            collection_name=self._collection,
            points_selector=qmodels.PointIdsList(points=[_point_uuid(id)]),
        )

    def close(self) -> None:
        """Close the underlying Qdrant client connection."""
        self._client.close()
