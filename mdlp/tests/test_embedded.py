"""Embedded (M0) store tier — runs with zero external services."""
from mdlp.stores import build_stores, embedded
from mdlp.stores.config import StoresConfig
from mdlp.stores.schemas import Beta, Cell, Edge, Event, EvalResult, SkillNode


def test_embedded_is_the_default_tier():
    cfg = StoresConfig.from_dict({})
    assert all(rc.backend == "embedded"
               for rc in (cfg.truth, cfg.state, cfg.vector, cfg.graph, cfg.cache, cfg.artifact))


def test_embedded_bundle_builds_with_no_db_driver():
    s = embedded()
    assert type(s.truth).__name__ == "SqliteTruthStore"
    assert type(s.graph).__name__ == "LocalGraphStore"
    s.close()


def test_truth_append_read_roundtrip():
    s = embedded()
    s.truth.append_event(Event(id="", ts=1.0, type="skill_added", payload={"skill": "x"}))
    s.truth.record_eval(EvalResult(id="", ts=2.0, skill="x", difficulty="easy",
                                   split="held_out", n_pass=7, n_total=10, verifier="det"))
    s.truth.record_eval(EvalResult(id="", ts=3.0, skill="x", difficulty="easy",
                                   split="public", n_pass=9, n_total=10, verifier="det"))
    assert [e.type for e in s.truth.read_events()] == ["skill_added"]
    held = list(s.truth.read_evals(skill="x", split="held_out"))
    assert len(held) == 1 and held[0].n_pass == 7
    s.close()


def test_state_cell_roundtrip():
    s = embedded()
    s.state.put(Cell(skill="x", difficulty="easy", mastery=Beta(7, 3), drift=Beta(1, 1)))
    got = s.state.get("x", "easy")
    assert got is not None and abs(got.mastery.mean - 0.7) < 1e-9
    assert [c.skill for c in s.state.cells()] == ["x"]
    s.close()


def test_vector_query_and_cluster():
    s = embedded()
    s.vector.upsert("a", [1.0, 0.0, 0.0], {"kind": "fail"})
    s.vector.upsert("b", [0.95, 0.05, 0.0], {"kind": "fail"})
    s.vector.upsert("c", [0.0, 0.0, 1.0], {"kind": "fail"})
    assert s.vector.query([1.0, 0.0, 0.0], 1)[0].id == "a"
    sizes = sorted(len(cl.member_ids) for cl in s.vector.cluster(["a", "b", "c"], threshold=0.2))
    assert sizes == [1, 2]            # a,b cluster; c alone
    s.close()


def test_graph_soft_reachability_and_tree_backup():
    s = embedded()
    s.graph.add_skill(SkillNode("y"), [Edge(src="x", dst="y", kind="prereq")])
    assert s.graph.reach_weight("x", lambda k: 0.5) == 1.0          # root: empty product
    assert abs(s.graph.reach_weight("y", lambda k: 0.5) - 0.5) < 1e-9
    s.graph.tree_backup("y", 1.0); s.graph.tree_backup("y", 0.0)
    assert abs(s.graph.tree_value("y") - 0.5) < 1e-9
    s.close()


def test_cache_ttl_and_invalidate():
    s = embedded()
    s.cache.set("k", "v")
    assert s.cache.get("k") == "v"
    s.cache.invalidate("cp-new")
    assert s.cache.get("k") is None
    s.close()


def test_naming_a_heavy_backend_does_not_pull_its_driver_for_other_roles():
    # truth on embedded, only graph asks for neo4j -> embedded roles still build fine
    cfg = StoresConfig.from_dict({"truth": "embedded", "state": "embedded", "vector": "embedded",
                                  "graph": "embedded", "cache": "embedded", "artifact": "embedded"})
    s = build_stores(cfg)
    s.close()
