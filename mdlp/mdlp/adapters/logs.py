"""Ingest the framework's canonical file logs into the MDLP TruthStore.

The architecture names `interactions.jsonl` / `audit.jsonl` / `evolution-log.jsonl` as
the agent-as-learner transition feed. This adapter projects them onto the ports:
  * every log line -> a truth Event (full provenance retained in the payload)
  * each board transition in audit.jsonl -> a per-agent EvalResult

NOTE ON SPLIT: board outcomes are PRODUCTION results (a task reaching `Done`), so they
are recorded as the `public` split. They are gameable and are NOT held-out — they drive
the descriptive competence view, never a commit/rollback decision. The `held_out` signal
that genuine learning needs comes from the live runner (see adapters/learning.py).
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path

from ..stores.schemas import Event, EvalResult
from .agents import agent_skill

_SKIP_ACTORS = {"—", "@you", "you", ""}
_SOURCES = [
    (".claude/memory/interactions.jsonl", "interaction"),
    (".claude/memory/evolution-log.jsonl", "evolution"),
    (".claude/memory/audit.jsonl", "transition"),
]


def _read_jsonl(path: Path) -> list[dict]:
    try:
        raw = path.read_text()
    except OSError:
        return []
    out = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _ts(rec: dict) -> float:
    v = rec.get("ts") or rec.get("date")
    if not v:
        return 0.0
    try:
        return datetime.datetime.fromisoformat(str(v)).timestamp()
    except ValueError:
        return 0.0


def classify_outcome(rec: dict):
    """Map an audit record to a pass/fail signal, or None for a neutral milestone.

    Handles both audit schemas in use:
      * board lifecycle (`to`): Done = pass; Blocked/Dropped = fail.
      * product-strategy squad (`confidence` / `outcome`): a numeric `confidence`
        clears the project's ≥80 gate; an `approve*` outcome = pass; a sent-back
        outcome (`escalate_human`/`iterate`/`reject`) = fail; pure progress
        milestones (brief-delivered, candidates-N, *synthesis) carry no signal.
    """
    to = rec.get("to")
    if to is not None:
        if to == "Done":
            return True
        if to in ("Blocked", "Dropped"):
            return False
        return None
    conf = rec.get("confidence")
    if isinstance(conf, (int, float)):
        return conf >= 80                      # the project's ≥80% confidence gate
    outcome = str(rec.get("outcome") or "")
    if outcome.startswith("approve"):          # approve_candidate_X / approved_candidate_X
        return True
    if outcome in ("escalate_human", "iterate", "reject", "rejected", "fail", "failed"):
        return False                           # reviewer sent it back — a first-try miss
    return None


def ingest(project_root, stores) -> dict:
    """Replay the project's file logs into `stores.truth`. Returns counts."""
    root = Path(project_root)
    truth = stores.truth
    n_events = n_evals = 0

    for rel, typ in _SOURCES:
        for rec in _read_jsonl(root / rel):
            truth.append_event(Event(
                id=str(rec.get("id") or ""),
                ts=_ts(rec),
                type=typ,
                payload=rec,
                actor=str(rec.get("actor") or rec.get("agent") or "mdlp"),
            ))
            n_events += 1

    for rec in _read_jsonl(root / ".claude/memory/audit.jsonl"):
        agent = rec.get("agent")
        if not agent or agent in _SKIP_ACTORS:
            continue
        outcome = classify_outcome(rec)
        if outcome is None:
            continue
        truth.record_eval(EvalResult(
            id=f"{rec.get('task', '')}:{rec.get('to') or rec.get('outcome') or ''}:{rec.get('ts', '')}",
            ts=_ts(rec),
            skill=agent_skill(agent),
            difficulty="task",
            split="public",                 # production outcome, not held-out
            n_pass=1 if outcome else 0,
            n_total=1,
            verifier="board-outcome" if rec.get("to") else "squad-outcome",
        ))
        n_evals += 1

    return {"events": n_events, "evals": n_evals}
