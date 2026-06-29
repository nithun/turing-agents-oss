#!/usr/bin/env bash
# mdlp-learn.sh — "learn from outcomes" step: ingest the project's latest board outcomes into
# MDLP so per-agent competence (and thus dispatch routing via `mdlp.cli route`) reflects what
# actually happened. This is the automation behind drive-by-competence agent selection.
#
#   bash scripts/mdlp-learn.sh [project_root]
#
# Designed to be SAFE on the every-turn Stop hook and at install time:
#   • no-op unless a store is actually scaled (mdlp.toml has a DSN) — the embedded floor
#     needs no ingest to function and we don't want to spin up DB I/O for nothing;
#   • mtime-gated — only ingests when the outcome log (audit.jsonl) changed since last time,
#     so the hot path is a couple of stat() calls on an idle turn;
#   • uses the project venv's python (the store drivers live there, not system python3);
#   • never blocks / never fails the caller (all errors swallowed; caller backgrounds it).
set -uo pipefail
ROOT="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
HOME_DIR="${TURING_HOME:-$HOME/.turing-agents}"
TOML="$HOME_DIR/mdlp.toml"

[ -f "$TOML" ] || exit 0                          # stores not configured -> embedded floor, skip
grep -q '://' "$TOML" 2>/dev/null || exit 0       # no scaled role -> nothing to ingest into

# the store drivers (psycopg/pymongo/...) live in the project venv, not system python3
PY="${PYTHON:-}"
[ -z "$PY" ] && [ -x "$ROOT/.venv/bin/python" ] && PY="$ROOT/.venv/bin/python"
[ -z "$PY" ] && PY="python3"

# only ingest when outcomes actually changed (cheap stat gate on the idle path)
MARK="$HOME_DIR/.mdlp-ingest-watermark"
SRC="$ROOT/.claude/memory/audit.jsonl"
[ -f "$SRC" ] || exit 0
if [ -f "$MARK" ] && [ "$SRC" -ot "$MARK" ]; then exit 0; fi

( cd "$ROOT/mdlp" 2>/dev/null && PYTHONPATH=. "$PY" -m mdlp.cli link "$ROOT" --write >/dev/null 2>&1 ) || true
touch "$MARK" 2>/dev/null || true
exit 0
