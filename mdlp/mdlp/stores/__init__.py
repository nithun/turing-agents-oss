"""MDLP data layer — the hybrid 5-store architecture as a pluggable library.

    from mdlp.stores import build_stores
    from mdlp.stores.config import StoresConfig

    stores = build_stores(StoresConfig.full())     # the complete 5-store hybrid
    # ...or mix tiers:
    stores = build_stores({"truth": "postgres://host/mdlp", "graph": "neo4j://host:7687"})

Backends are imported lazily, so an unused driver need not be installed: importing
``mdlp.stores`` pulls in no database client; only ``build_stores`` (for a selected
backend) imports that backend's module and its driver.
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Any, Union

from . import ports
from .config import RoleConfig, StoresConfig

__all__ = ["Stores", "build_stores", "StoresConfig", "RoleConfig"]


@dataclass
class Stores:
    """The bundle the algorithm receives. Depend on ports, not concrete databases."""
    truth: ports.TruthStore
    state: ports.StateStore
    vector: ports.VectorStore
    graph: ports.GraphStore
    cache: ports.CacheStore
    artifact: ports.ArtifactStore

    def close(self) -> None:
        for s in (self.cache, self.vector, self.graph, self.state, self.artifact, self.truth):
            try:
                s.close()
            except Exception:
                pass

    def __enter__(self) -> "Stores":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()


# role -> backend name -> (module, class). Lazy: modules import only when selected.
# The embedded tier (M0, zero-infra, stdlib) is the DEFAULT; the full tier is opt-in.
_EMB = "mdlp.stores.embedded.backends"
_REGISTRY: dict[str, dict[str, tuple[str, str]]] = {
    "truth": {
        "embedded":   (_EMB, "SqliteTruthStore"),
        "sqlite":     (_EMB, "SqliteTruthStore"),
        "postgres":   ("mdlp.stores.full.truth_postgres", "PostgresTruthStore"),
        "postgresql": ("mdlp.stores.full.truth_postgres", "PostgresTruthStore"),
    },
    "state": {
        "embedded": (_EMB, "SqliteStateStore"),
        "sqlite":   (_EMB, "SqliteStateStore"),
        "mongo":    ("mdlp.stores.full.state_mongo", "MongoStateStore"),
    },
    "vector": {
        "embedded":   (_EMB, "LocalVectorStore"),
        "local":      (_EMB, "LocalVectorStore"),
        "qdrant":     ("mdlp.stores.full.vector_qdrant", "QdrantVectorStore"),
        "pgvector":   ("mdlp.stores.full.vector_pgvector", "PgVectorStore"),
        "postgres":   ("mdlp.stores.full.vector_pgvector", "PgVectorStore"),
        "postgresql": ("mdlp.stores.full.vector_pgvector", "PgVectorStore"),
    },
    "graph": {
        "embedded": (_EMB, "LocalGraphStore"),
        "local":    (_EMB, "LocalGraphStore"),
        "networkx": (_EMB, "LocalGraphStore"),
        "neo4j":    ("mdlp.stores.full.graph_neo4j", "Neo4jGraphStore"),
    },
    "cache": {
        "embedded": (_EMB, "InProcCacheStore"),
        "inproc":   (_EMB, "InProcCacheStore"),
        "memory":   (_EMB, "InProcCacheStore"),
        "redis":    ("mdlp.stores.full.cache_redis", "RedisCacheStore"),
    },
    "artifact": {
        "embedded": (_EMB, "FsArtifactStore"),
        "fs":       (_EMB, "FsArtifactStore"),
        "local":    (_EMB, "FsArtifactStore"),
        "s3":       ("mdlp.stores.full.artifact_s3", "S3ArtifactStore"),
    },
}


def embedded(**options: Any) -> Stores:
    """The zero-infra M0 bundle: every role on the embedded tier. ``options`` (e.g.
    ``truth={"path": "mdlp.db"}``) are passed through to the matching role config."""
    spec: dict[str, Any] = {}
    for role in ("truth", "state", "vector", "graph", "cache", "artifact"):
        spec[role] = {"backend": "embedded", **options.get(role, {})}
    return build_stores(spec)


def _build(role: str, cfg: RoleConfig) -> Any:
    table = _REGISTRY[role]
    if cfg.backend not in table:
        raise ValueError(
            f"unknown backend {cfg.backend!r} for role {role!r}; "
            f"available: {sorted(table)}"
        )
    mod_name, cls_name = table[cfg.backend]
    try:
        mod = importlib.import_module(mod_name)
    except ImportError as e:
        raise ImportError(
            f"backend {cfg.backend!r} for role {role!r} needs an optional dependency "
            f"that is not installed ({e}). Install the matching extra, e.g. "
            f"`pip install mdlp[{cfg.backend}]` or `pip install mdlp[full]`."
        ) from e
    return getattr(mod, cls_name)(cfg)


def build_stores(config: Union[StoresConfig, dict]) -> Stores:
    """Wire each role to its configured backend and return the bundle."""
    if isinstance(config, dict):
        config = StoresConfig.from_dict(config)
    return Stores(
        truth=_build("truth", config.truth),
        state=_build("state", config.state),
        vector=_build("vector", config.vector),
        graph=_build("graph", config.graph),
        cache=_build("cache", config.cache),
        artifact=_build("artifact", config.artifact),
    )
