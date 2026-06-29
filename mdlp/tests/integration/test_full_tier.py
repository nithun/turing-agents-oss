"""Full 5-store tier integration tests — verify the heavy backends and the live linkage
against real services (the embedded tier covers the hermetic path; this verifies the
opt-in full tier).

Gated: bring the services up and opt in explicitly.
    docker compose up -d            # from the mdlp/ directory
    pip install -e ".[full]"        # the store drivers
    MDLP_INTEGRATION=1 pytest tests/integration
"""
import os

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("MDLP_INTEGRATION") != "1",
    reason="set MDLP_INTEGRATION=1 (and `docker compose up -d`) to run full-tier integration tests",
)


def _stores():
    from mdlp.stores import build_stores
    from mdlp.stores.config import StoresConfig
    return build_stores(StoresConfig.from_env())   # MDLP_STORE_* or localhost defaults


def test_truth_store_roundtrips_against_postgres():
    from mdlp.stores.schemas import Event
    stores = _stores()
    try:
        stores.truth.append_event(Event(id="it-1", ts=1.0, type="skill_added", payload={"skill": "x"}))
        assert any(e.type == "skill_added" for e in stores.truth.read_events())
    finally:
        stores.close()


def test_postgres_truth_store_is_idempotent_on_reappend():
    """Regression: the Postgres truth store must match the embedded store's INSERT-OR-REPLACE
    semantics — re-appending the same id (e.g. re-ingesting a project) must NOT crash, and is
    last-write-wins. (Before the fix, plain INSERT raised UniqueViolation on events_pkey.)"""
    from mdlp.stores import build_stores
    from mdlp.stores.schemas import Event, EvalResult
    pg = os.environ.get("MDLP_STORE_TRUTH", "postgresql://localhost/mdlp")
    stores = build_stores({"truth": pg})
    try:
        truth = stores.truth
        truth.append_event(Event(id="idem-1", ts=1.0, type="t", payload={"v": 1}, actor="a"))
        truth.append_event(Event(id="idem-1", ts=2.0, type="t", payload={"v": 2}, actor="a"))  # no crash
        ev = [e for e in truth.read_events() if e.id == "idem-1"]
        assert len(ev) == 1 and ev[0].payload.get("v") == 2          # last-write-wins
        r = EvalResult(id="idem-eval-1", ts=1.0, skill="agent:x", difficulty="task",
                       split="public", n_pass=1, n_total=1, verifier="board-outcome")
        truth.record_eval(r)
        truth.record_eval(r)                                          # duplicate id, no crash
    finally:
        stores.close()


def test_pgvector_store_roundtrips_against_postgres():
    """The pgvector backend (Postgres vector role instead of Qdrant): upsert -> cosine query
    (similarity scores) -> kind filter -> single-linkage cluster -> delete, against a real
    Postgres+pgvector. Uses a throwaway small-dim table so it never collides with real data."""
    from mdlp.stores import build_stores
    dsn = os.environ.get("MDLP_STORE_VECTOR", "pgvector://localhost:5433/mdlp")
    stores = build_stores({"vector": {"backend": "pgvector", "dsn": dsn,
                                       "options": {"dim": 4, "table": "mdlp_vec_it"}}})
    v = stores.vector
    try:
        v.upsert("a", [1, 0, 0, 0], {"kind": "k1"})
        v.upsert("b", [0.92, 0.1, 0, 0], {"kind": "k1"})
        v.upsert("c", [0, 0, 0, 1], {"kind": "k2"})
        hits = v.query([1, 0, 0, 0], k=3)
        assert [h.id for h in hits][:2] == ["a", "b"]          # cosine-nearest first
        assert hits[0].score > 0.99 and hits[0].score >= hits[1].score
        assert [h.id for h in v.query([1, 0, 0, 0], k=3, kind="k2")] == ["c"]   # kind filter
        clusters = v.cluster(["a", "b", "c"], threshold=0.2)
        groups = sorted(sorted(cl.member_ids) for cl in clusters)
        assert groups == [["a", "b"], ["c"]]                   # single-linkage groups a,b
        v.delete("a")
        assert "a" not in [h.id for h in v.query([1, 0, 0, 0], k=3)]
    finally:
        import psycopg
        pg = dsn.replace("pgvector://", "postgresql://")
        with psycopg.connect(pg, autocommit=True) as cn:
            cn.execute("DROP TABLE IF EXISTS mdlp_vec_it")
        stores.close()


def test_link_project_against_live_tier(tmp_path):
    """Ingest a tiny synthetic project into the live full tier and project competence."""
    import json

    from mdlp.adapters import link_project
    (tmp_path / ".claude" / "agents").mkdir(parents=True)
    (tmp_path / ".claude" / "memory").mkdir(parents=True)
    (tmp_path / ".claude" / "agents" / "scout.md").write_text("---\nname: scout\n---\n")
    (tmp_path / ".claude" / "memory" / "audit.jsonl").write_text(
        json.dumps({"ts": "2026-06-22T10:00:00", "agent": "scout", "task": "T-1", "to": "Done"}) + "\n")
    (tmp_path / ".claude" / "memory" / "interactions.jsonl").write_text("")
    (tmp_path / ".claude" / "memory" / "evolution-log.jsonl").write_text("")

    stores = _stores()
    try:
        summary = link_project(str(tmp_path), stores)
        assert "scout" in summary["agents"]
        assert summary["competence"]["scout"] is not None
    finally:
        stores.close()
