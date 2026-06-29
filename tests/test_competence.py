"""MDLP competence in the dashboard — the file-native bridge: mdlp writes
`.claude/memory/mdlp-competence.json`, app_model() reads it (app/ never imports mdlp)."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import turing_core  # noqa: E402


def _agent(root, name):
    (Path(root) / ".claude" / "agents" / f"{name}.md").write_text(f"---\nname: {name}\n---\n")


def test_app_model_attaches_competence_from_the_projection(turing_home, make_project):
    p = make_project()
    _agent(p["path"], "scout")
    (Path(p["path"]) / ".claude" / "memory" / "mdlp-competence.json").write_text(
        json.dumps({"generated": "2026-06-22T10:00:00",
                    "agents": {"scout": {"mean": 0.82, "se": 0.05, "n": 12}}}))
    turing_core.register(p["path"])
    agents = {a["name"]: a for a in turing_core.app_model()["agents"]}
    assert agents["scout"]["competence"]["mean"] == 0.82


def test_app_model_competence_is_none_without_the_file(turing_home, make_project):
    p = make_project()
    _agent(p["path"], "x")
    turing_core.register(p["path"])
    agents = {a["name"]: a for a in turing_core.app_model()["agents"]}
    assert agents["x"]["competence"] is None      # absent file → graceful, no crash


def test_dashboard_renders_the_competence_column(turing_home, make_project):
    turing_core.register(make_project()["path"])
    html = turing_core.render_app()
    assert "Competence" in html and "function compCell" in html
