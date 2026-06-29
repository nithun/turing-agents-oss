"""Hermetic test of the arena's routing/eval math (no claude). Given a real double-dissociation
outcome matrix — each specialist good ONLY at its own kind — per-kind competence routing must
beat both round-robin and the best single agent. (The claude-built matrix is exercised separately
by the gated live run; here we prove the policy logic deterministically.)"""
from mdlp.arena import evaluate, make_tasks


def _double_dissociation_matrix(tasks):
    """acme-specialist passes iff task.kind=='acme'; zeta-specialist iff kind=='zeta'."""
    m = {}
    for t in tasks:
        m[("acme-specialist", t.id)] = (t.kind == "acme")
        m[("zeta-specialist", t.id)] = (t.kind == "zeta")
    return m


def test_per_kind_routing_beats_round_robin_and_best_single():
    tasks = make_tasks(["CAT", "DOG", "SUN", "MAP", "TREE", "FISH"])   # 12 tasks, 2 kinds
    matrix = _double_dissociation_matrix(tasks)
    r = evaluate(tasks, matrix, seed=3)
    # routing learns "acme-specialist for acme, zeta-specialist for zeta" -> ~perfect on held-out
    assert r["routing_pass"] == r["n_test"]                 # picks the right specialist every time
    assert r["routing_beats_rr"] and r["routing_pass"] > r["round_robin_pass"]
    # the killer point: NO single agent is good at both, so best-single can't match routing
    assert r["routing_beats_single"] and r["routing_pass"] > r["best_single_pass"]


def test_no_real_gap_means_routing_cannot_help():
    """Honesty check: if both agents are equally (in)competent, routing must NOT claim a win —
    it ties round-robin. Routing only earns its keep when agents genuinely differ."""
    tasks = make_tasks(["CAT", "DOG", "SUN", "MAP"])
    matrix = {(a, t.id): (t.kind == "acme") for t in tasks for a in ("acme-specialist", "zeta-specialist")}
    r = evaluate(tasks, matrix, seed=0)
    assert r["routing_pass"] == r["round_robin_pass"] == r["best_single_pass"]   # no gap -> no edge
