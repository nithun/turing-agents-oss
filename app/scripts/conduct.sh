#!/usr/bin/env bash
# conduct.sh — the conductor daemon runner.
#
# One central tick over ALL registered projects: refresh status, surface issues,
# regenerate the dashboard, and trigger an evolve for any project with new session
# activity (each project's own evolve.sh applies its own safety rules). This is the
# autonomous fleet manager — run by launchd (see install-conductor.sh) or by hand.
#
# Pause the whole fleet:  touch ~/.turing-agents/DISABLED   (resume: delete it)
set -uo pipefail

APP="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"          # the app/ dir
TURING_HOME="${TURING_HOME:-$HOME/.turing-agents}"
LOCK="$TURING_HOME/.conductor.lock"
DISABLED="$TURING_HOME/DISABLED"
mkdir -p "$TURING_HOME"

[ -f "$DISABLED" ]            && { echo "fleet DISABLED — exiting"; exit 0; }
[ -n "${TURING_CONDUCTOR:-}" ] && exit 0   # recursion guard

# lock (atomic; clear if stale > 2h)
if ! mkdir "$LOCK" 2>/dev/null; then
  if [ -n "$(find "$LOCK" -prune -mmin +120 2>/dev/null)" ]; then rmdir "$LOCK" 2>/dev/null || rm -rf "$LOCK"; mkdir "$LOCK" 2>/dev/null || exit 0; else exit 0; fi
fi
trap 'rmdir "$LOCK" 2>/dev/null || rm -rf "$LOCK"' EXIT

PY="$(command -v python3 || echo python3)"
TURING_CONDUCTOR=1 "$PY" "$APP/cli/turing" conduct --evolve --autopilots >>"$TURING_HOME/conductor.log" 2>&1
