#!/usr/bin/env bash
# install-conductor.sh — turn on the autonomous fleet conductor (one launchd daemon
# managing ALL registered projects). Opt-in: a fleet tick triggers each project's
# headless evolve, so you enable it deliberately.
#
#   app/scripts/install-conductor.sh            generate + load the daemon
#   app/scripts/install-conductor.sh --remove   unload + remove it
set -uo pipefail

APP="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TURING_HOME="${TURING_HOME:-$HOME/.turing-agents}"
LA_DIR="$HOME/Library/LaunchAgents"
LABEL="com.turing-agents.conductor"
PLIST="$LA_DIR/$LABEL.plist"
TEMPLATE="$APP/scripts/launchd/conductor.plist.template"

if [ "${1:-}" = "--remove" ]; then
  launchctl unload "$PLIST" 2>/dev/null || true
  rm -f "$PLIST" && echo "conductor removed."
  exit 0
fi

mkdir -p "$LA_DIR" "$TURING_HOME"
chmod +x "$APP"/scripts/*.sh "$APP"/cli/turing 2>/dev/null || true

PY="$(command -v python3 || true)"
[ -z "$PY" ] && { echo "python3 not found"; exit 1; }
PYDIR="$(dirname "$PY")"
CLAUDEDIR="$(dirname "$(command -v claude 2>/dev/null || echo "$HOME/.local/bin/claude")")"
PATHVAL="$PYDIR:$CLAUDEDIR:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

sed -e "s#__APP_DIR__#$APP#g" \
    -e "s#__PATH__#$PATHVAL#g" \
    -e "s#__TURING_HOME__#$TURING_HOME#g" \
    "$TEMPLATE" > "$PLIST"
echo "generated $PLIST"

echo "⚠  The conductor triggers each project's headless evolve (relaxed permissions,"
echo "   scoped to framework files only). Pause anytime: touch $TURING_HOME/DISABLED"
launchctl unload "$PLIST" 2>/dev/null || true
if launchctl load "$PLIST" 2>/dev/null; then
  echo "✓ conductor loaded — manages all registered projects every ~25 min."
  echo "  digest: $TURING_HOME/FLEET-LOG.md   ·   remove: app/scripts/install-conductor.sh --remove"
else
  echo "✗ launchctl load failed; plist is at $PLIST"
fi
