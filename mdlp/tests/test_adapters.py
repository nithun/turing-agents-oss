"""Agent↔MDLP linkage logic — tested through the PORTS with in-test fakes (test
doubles, not a store tier). The real full-tier path is covered by
tests/integration/ (Docker). These verify discovery, ingestion, and the competence
projection are correct independent of any database."""
import json

import pytest

from mdlp.adapters import (
    BoardOutcomeVerifier,
    LiveRunnerVerifier,
    agent_skill,
    discover_agents,
    ingest,
    link_project,
)


# --- minimal in-test port doubles (implement only what the adapters touch) ---
class FakeTruth:
    def __init__(self):
        self.events, self.evals = [], []

    def append_event(self, ev):
        self.events.append(ev)
        return ev.id or str(len(self.events))

    def record_eval(self, r, lineage=None):
        self.evals.append(r)
        return r.id

    def read_events(self, *, type=None, since=None):
        return [e for e in self.events if type is None or e.type == type]

    def read_evals(self, *, skill=None, split=None):
        return [r for r in self.evals
                if (skill is None or r.skill == skill) and (split is None or r.split == split)]

    def lineage(self, cid):
        return None

    def close(self):
        pass


class FakeState:
    def __init__(self):
        self.d = {}

    def get(self, s, d, context=None):
        return self.d.get(f"{s}|{d}|{context or ''}")

    def put(self, cell):
        self.d[cell.key] = cell

    def cells(self, *, skill=None):
        return [c for c in self.d.values() if skill is None or c.skill == skill]

    def snapshot(self, cid):
        pass

    def close(self):
        pass


class FakeStores:
    def __init__(self):
        self.truth, self.state = FakeTruth(), FakeState()

    def close(self):
        pass


def _project(root, agents, audit):
    (root / ".claude" / "agents").mkdir(parents=True)
    (root / ".claude" / "memory").mkdir(parents=True)
    for name in agents:
        (root / ".claude" / "agents" / f"{name}.md").write_text(
            f"---\nname: {name}\ndescription: the {name} agent\ntools: [Read, Write]\nmodel: sonnet\n---\n")
    (root / ".claude" / "memory" / "audit.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in audit))
    (root / ".claude" / "memory" / "interactions.jsonl").write_text("")
    (root / ".claude" / "memory" / "evolution-log.jsonl").write_text("")
    return root


def test_discovery_includes_current_and_future_agents(tmp_path):
    root = _project(tmp_path, ["scout", "dispatcher"], [])
    assert {a.name for a in discover_agents(root)} == {"scout", "dispatcher"}
    # a FUTURE agent links automatically the moment its file exists — no registration
    (root / ".claude" / "agents" / "new-agent.md").write_text("---\nname: new-agent\n---\n")
    assert "new-agent" in {a.name for a in discover_agents(root)}


def test_ingest_maps_transitions_to_per_agent_public_evals(tmp_path):
    audit = [
        {"ts": "2026-06-22T10:00:00", "agent": "scout", "task": "T-1", "to": "Done"},
        {"ts": "2026-06-22T11:00:00", "agent": "scout", "task": "T-2", "to": "Blocked"},
        {"ts": "2026-06-22T12:00:00", "agent": "scout", "task": "T-4", "to": "In Progress"},  # neutral
        {"ts": "2026-06-22T13:00:00", "agent": "@you", "task": "T-3", "to": "Done"},           # skipped
    ]
    root = _project(tmp_path, ["scout"], audit)
    st = FakeStores()
    counts = ingest(root, st)
    assert counts["evals"] == 2                       # Done + Blocked; neutral + @you excluded
    evals = st.truth.read_evals(skill=agent_skill("scout"))
    assert sum(e.n_pass for e in evals) == 1 and all(e.split == "public" for e in evals)
    assert counts["events"] >= 4                       # every audit line is also a truth event


def test_competence_projection_reflects_real_outcomes(tmp_path):
    audit = [{"ts": f"2026-06-22T{h:02d}:00:00", "agent": "good", "task": f"G{h}", "to": "Done"}
             for h in range(6)]
    audit += [{"ts": f"2026-06-22T{h:02d}:30:00", "agent": "bad", "task": f"B{h}", "to": "Blocked"}
              for h in range(6)]
    root = _project(tmp_path, ["good", "bad"], audit)
    st = FakeStores()
    link = link_project(root, st)
    assert set(link["agents"]) == {"good", "bad"}
    assert link["competence"]["good"].mean > link["competence"]["bad"].mean


def test_board_outcome_verifier_is_public_signal():
    v = BoardOutcomeVerifier()
    assert v.split == "public"
    assert v.verify("scout", {"to": "Done"}) is True
    assert v.verify("scout", {"to": "Blocked"}) is False


def test_live_runner_verifier_is_gated():
    v = LiveRunnerVerifier()                          # no runner wired
    assert v.split == "held_out"
    with pytest.raises(NotImplementedError):
        v.verify("scout", {})


def test_cli_link_write_produces_competence_json(tmp_path, monkeypatch):
    from mdlp import cli
    monkeypatch.setenv("TURING_HOME", str(tmp_path / "home"))   # embedded tier, zero infra
    for r in ("TRUTH", "STATE", "VECTOR", "GRAPH", "CACHE", "ARTIFACT"):
        monkeypatch.delenv(f"MDLP_STORE_{r}", raising=False)
    root = _project(tmp_path, ["golden-circle-approver"],
                    [{"agent": "golden-circle-approver", "task": "T", "ts": "2026-06-22T10:00:00",
                      "outcome": "approve_candidate_1"}])
    assert cli.main(["link", str(root), "--write"]) == 0
    f = root / ".claude" / "memory" / "mdlp-competence.json"
    assert f.exists()
    data = json.loads(f.read_text())
    assert "golden-circle-approver" in data["agents"]


def test_classify_outcome_handles_both_audit_schemas():
    from mdlp.adapters import classify_outcome
    # board lifecycle schema
    assert classify_outcome({"to": "Done"}) is True
    assert classify_outcome({"to": "Blocked"}) is False
    assert classify_outcome({"to": "In Progress"}) is None
    # product-strategy squad schema (confidence gate + outcome verbs)
    assert classify_outcome({"confidence": 86}) is True       # ≥ 80 gate
    assert classify_outcome({"confidence": 76}) is False
    assert classify_outcome({"outcome": "approve_candidate_4"}) is True
    assert classify_outcome({"outcome": "escalate_human"}) is False
    assert classify_outcome({"outcome": "candidates-3"}) is None   # neutral milestone
    # reviewer "sent it back" verdicts are first-try misses (fail), not neutral —
    # this is what carries the documentation squad's approve/iterate gate into competence
    assert classify_outcome({"outcome": "iterate"}) is False
    assert classify_outcome({"outcome": "reject"}) is False
    assert classify_outcome({"outcome": "approve"}) is True
    # a real emitted row (scripts/outcome.sh): producer credited, reviewer as verified_by
    assert classify_outcome(
        {"agent": "docs-writer", "task": "docs-x", "outcome": "approve",
         "verified_by": "docs-reviewer"}) is True


def test_ingest_reads_strategy_squad_outcomes(tmp_path):
    audit = [
        {"agent": "golden-circle-approver", "task": "T-GC", "outcome": "approve_candidate_4", "ts": "2026-06-22T14:15Z"},
        {"agent": "golden-circle-reviewer", "task": "T-GC", "confidence": 76, "outcome": "escalate_human", "ts": "2026-06-22T14:15Z"},
    ]
    root = _project(tmp_path, ["golden-circle-approver", "golden-circle-reviewer"], audit)
    st = FakeStores()
    counts = ingest(root, st)
    assert counts["evals"] == 2
    link = link_project(root, st)
    assert link["competence"]["golden-circle-approver"].mean > link["competence"]["golden-circle-reviewer"].mean
