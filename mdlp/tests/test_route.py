"""Probabilistic dispatch routing (B-026): pick the agent most likely to succeed from real
ingested competence, Thompson-sampled so a strong track record is exploited while an unproven
agent is still explored (never starved)."""
import random

from mdlp.adapters.agents import agent_skill
from mdlp.route import route
from mdlp.state import Posterior


def _comp(**kv):
    """Build a competence dict keyed like project_competence (by agent_skill)."""
    return {agent_skill(n): Posterior(m, se, nn) for n, (m, se, nn) in kv.items()}


def test_route_favors_the_higher_competence_agent():
    comp = _comp(strong=(0.90, 0.05, 30.0), weak=(0.40, 0.05, 30.0))
    wins = {"strong": 0, "weak": 0}
    for s in range(200):
        wins[route(["strong", "weak"], comp, rng=random.Random(s))["pick"]] += 1
    assert wins["strong"] > wins["weak"] * 3        # exploits the better observed track record


def test_route_explores_an_unproven_agent():
    comp = _comp(proven=(0.55, 0.05, 30.0))         # 'rookie' has no competence entry
    picks = {route(["proven", "rookie"], comp, rng=random.Random(s))["pick"] for s in range(60)}
    assert "rookie" in picks                        # unproven is explored, not starved


def test_route_exposes_auditable_evidence():
    comp = _comp(a=(0.80, 0.10, 10.0))
    r = route(["a", "b"], comp, rng=random.Random(1))
    assert r["pick"] in ("a", "b")
    ev = {x["agent"]: x["competence"] for x in r["ranked"]}
    assert ev["a"]["mean"] == 0.8 and ev["a"]["n"] == 10.0
    assert ev["b"] is None                          # no signal -> shown as such, not invented


def test_route_empty_candidates_is_safe():
    assert route([], {}, rng=random.Random(0))["pick"] is None
