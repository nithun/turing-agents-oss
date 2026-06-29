"""Contract / smoke tests for the data layer — run with NO databases installed.

These verify the stdlib-only surface: the ports, the factory's lazy-loading and error
messages, config parsing, and schema round-trips. Live integration tests against real
Postgres/Mongo/Qdrant/Neo4j/Redis/S3 live elsewhere (gated behind docker-compose).
"""
from __future__ import annotations

import importlib

import pytest


def test_import_core_needs_no_db_driver():
    # Importing the package must not pull in any database client.
    s = importlib.import_module("mdlp.stores")
    assert hasattr(s, "build_stores")
    assert set(s._REGISTRY) == {"truth", "state", "vector", "graph", "cache", "artifact"}


def test_ports_are_runtime_checkable():
    from mdlp.stores import ports

    for name in ("TruthStore", "StateStore", "VectorStore", "GraphStore", "CacheStore", "ArtifactStore"):
        proto = getattr(ports, name)
        # a bare object does not satisfy the protocol
        assert not isinstance(object(), proto)


def test_config_parses_urls_to_backends():
    from mdlp.stores.config import StoresConfig

    cfg = StoresConfig.from_dict(
        {
            "truth": "postgres://u@h/mdlp",
            "state": "mongodb://h:27017/mdlp",
            "vector": "qdrant://h:6333",
            "graph": "neo4j://h:7687",
            "cache": "redis://h:6379/0",
            "artifact": "s3://bucket",
        }
    )
    assert cfg.truth.backend == "postgres"
    assert cfg.state.backend == "mongo"        # mongodb -> mongo alias
    assert cfg.vector.backend == "qdrant"
    assert cfg.graph.backend == "neo4j"
    assert cfg.cache.backend == "redis"
    assert cfg.artifact.backend == "s3"        # minio/s3 alias
    assert cfg.truth.dsn == "postgres://u@h/mdlp"


def test_unknown_backend_is_a_clear_value_error():
    from mdlp.stores import build_stores

    with pytest.raises(ValueError) as e:
        build_stores({"truth": "cassandra://h"})
    assert "unknown backend" in str(e.value)


def test_full_backend_without_driver_raises_helpful_importerror(monkeypatch):
    import importlib

    from mdlp.stores import build_stores

    # Simulate a MISSING driver (robust regardless of what's installed in the dev env — the
    # real drivers may now be present): force the backend module import to fail, and assert
    # the factory turns it into a helpful ImportError naming the extra. Also avoids any real
    # connection attempt (which would otherwise hang on a timeout).
    real_import = importlib.import_module

    def fake_import(name, *a, **k):
        if name == "mdlp.stores.full.truth_postgres":
            raise ImportError("No module named 'psycopg'")
        return real_import(name, *a, **k)

    monkeypatch.setattr(importlib, "import_module", fake_import)
    with pytest.raises(ImportError) as e:
        build_stores({"truth": "postgresql://localhost/mdlp"})
    msg = str(e.value)
    assert "optional dependency" in msg
    assert "mdlp[" in msg


def test_beta_posterior_math_and_roundtrip():
    from mdlp.stores.schemas import Beta

    b = Beta(8.0, 2.0)
    assert abs(b.mean - 0.8) < 1e-9
    assert b.n_eff == 10.0
    assert b.var > 0
    assert Beta.from_dict(b.as_dict()) == b


def test_cell_key_is_stable():
    from mdlp.stores.schemas import Beta, Cell

    c = Cell(skill="parse", difficulty="hard", mastery=Beta(1, 1), drift=Beta(1, 1))
    assert c.key == "parse|hard|"
    c2 = Cell(skill="parse", difficulty="hard", mastery=Beta(1, 1), drift=Beta(1, 1), context="ctxA")
    assert c2.key == "parse|hard|ctxA"
