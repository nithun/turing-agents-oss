"""mdlp CLI — link a Turing Agents project to MDLP and report per-agent competence.

    python -m mdlp.cli link /path/to/project          # embedded tier by default — zero infra
    python -m mdlp.cli link . --report

Runs zero-infra on the embedded tier by default. Scale a role by pointing it at a full-tier
backend via MDLP_STORE_* (e.g. `MDLP_STORE_TRUTH=postgres://…`) with `pip install -e ".[full]"`
and the service up (docker-compose.yml or a brew install); a missing driver/service exits
with a clear hint.
"""
from __future__ import annotations

import argparse
import sys

from .adapters import discover_agents, link_project
from .stores import build_stores
from .stores.config import StoresConfig


def _cmd_link(args) -> int:
    try:
        stores = build_stores(StoresConfig.load())   # mdlp.toml (brew-scaled) -> env -> embedded
    except ImportError as e:
        print(f"error: {e}", file=sys.stderr)
        print("hint: a scaled role needs its driver — `pip install -e \".[postgres]\"` "
              "(or run `bash mdlp/setup-stores.sh`)", file=sys.stderr)
        return 2
    except Exception as e:  # connection refused, etc.
        print(f"error: cannot reach the scaled store ({e}).", file=sys.stderr)
        print("hint: scale a role onto a native service with `bash mdlp/setup-stores.sh` "
              "(brew), or unset it in ~/.turing-agents/mdlp.toml to use embedded.", file=sys.stderr)
        return 2
    try:
        summary = link_project(args.project, stores)
    finally:
        stores.close()
    print(f"linked {len(summary['agents'])} agent(s); "
          f"ingested {summary['ingested']['events']} events, {summary['ingested']['evals']} evals")
    if args.write:
        _write_competence(args.project, summary["competence"])
    if args.report:
        for name in summary["agents"]:
            c = summary["competence"].get(name)
            if c is None:
                print(f"  {name:<28} (no eval signal yet)")
            else:
                print(f"  {name:<28} competence={c.mean:.2f} ± {c.se:.2f}  (n={c.n:.0f})")
    return 0


def _write_competence(project: str, competence: dict) -> None:
    """Write the per-agent competence projection the dashboard reads (the file-native
    bridge: the framework's app/ never imports mdlp — it reads this file)."""
    import datetime
    import json
    from pathlib import Path

    out = {
        "generated": datetime.datetime.now().isoformat(timespec="seconds"),
        "agents": {
            name: (None if c is None else
                   {"mean": round(c.mean, 4), "se": round(c.se, 4), "n": c.n})
            for name, c in competence.items()
        },
    }
    path = Path(project) / ".claude" / "memory" / "mdlp-competence.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2))
    print(f"wrote {path}")


def _cmd_route(args) -> int:
    """Pick the agent most likely to succeed at a task, from ingested competence (B-026).
    The dispatcher shells out to this after it picks the candidates that fit per squads.md;
    MDLP ranks them by observed P(success). No competence signal yet -> explores (so the
    dispatcher can still fall back to the squads.md rule)."""
    import json
    import random

    from .adapters import project_competence
    from .route import route
    try:
        stores = build_stores(StoresConfig.load())
    except Exception as e:
        print(json.dumps({"pick": None, "error": str(e)}))   # caller falls back to squads.md
        return 0
    try:
        comp = project_competence(stores, split="public")     # read current competence (no re-ingest)
    finally:
        stores.close()
    candidates = [c.strip() for c in args.candidates.split(",") if c.strip()]
    res = route(candidates, comp, rng=random.Random(args.seed))
    print(json.dumps(res, indent=2) if args.json else f"route -> {res['pick']}")
    return 0


def _cmd_agents(args) -> int:
    for a in discover_agents(args.project):
        print(f"  {a.name:<28} {a.model or '—':<10} {a.description[:60]}")
    return 0


def _cmd_bench(args) -> int:
    import json

    from .bench import format_report, run_benchmark
    r = run_benchmark()
    print(json.dumps(r, indent=2) if args.json else format_report(r))
    return 0


def _cmd_stores(args) -> int:
    """Report the store tier: per-role backend + whether the service is installed/running.
    `--json` is what the desktop app's Stores view reads (via `serve.py`, shelling out)."""
    import json

    from .stores.provision import detect_status
    s = detect_status()
    if args.json:
        print(json.dumps(s))
        return 0
    print(f"MDLP stores  (config: {s['toml']}{'  — brew missing' if not s['brew'] else ''})")
    for r in s["roles"]:
        tier = r["label"] if r["scaled"] else "embedded (zero-infra)"
        mark = ("running" if r["running"] else ("installed" if r["installed"] else "not installed"))
        print(f"  {r['role']:<7} {tier:<22} [{mark}]  {r['dsn'] or '—'}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="mdlp", description="MDLP — link agents, report competence")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("link", help="ingest a project's logs and report per-agent competence")
    p.add_argument("project")
    p.add_argument("--report", action="store_true")
    p.add_argument("--write", action="store_true",
                   help="write .claude/memory/mdlp-competence.json for the dashboard to show")
    p = sub.add_parser("route", help="pick the agent most likely to succeed at a task (B-026)")
    p.add_argument("--project", default=".")
    p.add_argument("--candidates", required=True, help="comma-separated candidate agent names")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("agents", help="list every linkable agent in a project")
    p.add_argument("project")
    p = sub.add_parser("bench", help="measure the ALGORITHM (no project data) — share to help improve it")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("stores", help="report the store tier (per-role backend, installed/running)")
    p.add_argument("--status", action="store_true", help="(default) show per-role status")
    p.add_argument("--json", action="store_true", help="machine-readable; what the desktop app reads")
    a = ap.parse_args(argv)
    if a.cmd == "link":
        return _cmd_link(a)
    if a.cmd == "route":
        return _cmd_route(a)
    if a.cmd == "agents":
        return _cmd_agents(a)
    if a.cmd == "bench":
        return _cmd_bench(a)
    if a.cmd == "stores":
        return _cmd_stores(a)
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
