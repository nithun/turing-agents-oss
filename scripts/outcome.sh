#!/usr/bin/env bash
# outcome.sh — record a VERIFIED outcome for an agent's work, so MDLP competence
# (and dispatch routing via `mdlp.cli link`/`route`) learns from what actually
# passed verification. This is the "close the loop with real data" emitter.
#
# A verified outcome is a GATE's verdict on a PRODUCER's output — a reviewer
# approving/iterating a draft, an approver clearing a candidate, a Review→Done.
# `mdlp/mdlp/adapters/logs.py::classify_outcome` maps it to pass/fail:
#   approve* -> pass ;  iterate/reject/escalate_human/fail -> fail (a first-try miss).
# Pure progress steps (drafted, candidates-N, synthesis) are NOT outcomes — omit them;
# only a verified pass/fail belongs here.
#
#   scripts/outcome.sh <agent> <task> <approve|iterate|reject> [verified_by]
#
# Examples:
#   scripts/outcome.sh docs-writer docs-turing-agents iterate docs-reviewer   # sent back
#   scripts/outcome.sh docs-writer docs-turing-agents approve docs-reviewer    # passed the gate
#
# Attribute to the PRODUCER (the agent whose output was judged), NOT the reviewer —
# competence routes work to the best producer. The Stop hook's mdlp-learn.sh then
# ingests it on the next turn (or run `mdlp.cli link <root> --write` directly).
set -euo pipefail
AGENT="${1:?usage: outcome.sh <agent> <task> <approve|iterate|reject> [verified_by]}"
TASK="${2:?task}"
OUTCOME="${3:?approve|iterate|reject}"
BY="${4:-gate}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
AUDIT="$ROOT/.claude/memory/audit.jsonl"
TS="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
mkdir -p "$(dirname "$AUDIT")"
python3 - "$AGENT" "$TASK" "$OUTCOME" "$BY" "$TS" >> "$AUDIT" <<'PY'
import json, sys
a, t, o, b, ts = sys.argv[1:6]
print(json.dumps({"agent": a, "task": t, "outcome": o, "verified_by": b, "ts": ts}))
PY
echo "outcome recorded: $AGENT · $TASK -> $OUTCOME (verified_by $BY)"
