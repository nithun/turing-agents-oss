#!/usr/bin/env bash
# Build a standalone, double-click macOS app from the desktop shell — "install like
# Claude Desktop". Run on macOS, from the repo root, with your venv active.
#
#   bash desktop/build.sh            # -> "dist/Turing Agents.app" (+ dist/Turing-Agents.dmg)
#
# The .app is self-contained (its own Python + the control plane + dashboard + MDLP-embedded).
# It is UNSIGNED — fine for your own Mac (right-click → Open once). To share it so it opens
# cleanly on OTHER Macs, code-sign + notarize it (steps printed at the end; needs an Apple
# Developer ID). Executing/evolving agents needs the `claude` CLI installed.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "==> dependencies (py2app, pywebview, MDLP embedded tier)"
python -m pip install -q py2app "pywebview>=5.0"
# Bundle MDLP at the EMBEDDED tier only — the full-tier DB drivers ship native dylibs py2app
# can't relocate, and are excluded in setup_py2app.py. A user who scales a store installs its
# driver into their own Python (mdlp/setup-stores.sh), not the frozen bundle.
[ -d mdlp/mdlp ] && python -m pip install -q -e ./mdlp || true

echo "==> clean previous build"
rm -rf build dist

echo "==> build the .app"
python desktop/setup_py2app.py py2app

APP="dist/Turing Agents.app"
[ -d "$APP" ] || { echo "build failed: $APP not produced"; exit 1; }
echo "==> built: $APP"

# Optional code-signing — set CODESIGN_ID to your "Developer ID Application: NAME (TEAMID)".
# Sign the .app BEFORE packaging the dmg so the dmg ships the signed app.
if [ -n "${CODESIGN_ID:-}" ]; then
  echo "==> code-signing: $CODESIGN_ID"
  codesign --deep --force --options runtime --sign "$CODESIGN_ID" "$APP"
  codesign --verify --strict "$APP" && echo "    ✓ signature valid" || echo "    ⚠ verify reported issues"
else
  echo "==> unsigned (set CODESIGN_ID=… to sign — see notes below)"
fi

if command -v hdiutil >/dev/null 2>&1; then
  echo "==> package a .dmg"
  hdiutil create -volname "Turing Agents" -srcfolder "$APP" -ov -format UDZO \
    "dist/Turing-Agents.dmg" >/dev/null
  echo "    dist/Turing-Agents.dmg"
fi

# Optional notarization — needs CODESIGN_ID plus AC_APPLE_ID / AC_TEAM_ID / AC_PASSWORD
# (an app-specific password). One command end-to-end once those are set.
if [ -n "${CODESIGN_ID:-}" ] && [ -n "${AC_APPLE_ID:-}" ] && [ -n "${AC_TEAM_ID:-}" ] && [ -n "${AC_PASSWORD:-}" ]; then
  echo "==> notarizing dist/Turing-Agents.dmg"
  xcrun notarytool submit "dist/Turing-Agents.dmg" --apple-id "$AC_APPLE_ID" \
    --team-id "$AC_TEAM_ID" --password "$AC_PASSWORD" --wait
  xcrun stapler staple "$APP" && echo "    ✓ stapled — opens cleanly on other Macs"
fi

cat <<'NEXT'

Done. Next:
  • Use it yourself:  open dist/, right-click "Turing Agents.app" -> Open (once) to trust it,
                      then drag it to /Applications.
  • Share it (opens cleanly on other Macs) — set these env vars and re-run build.sh; it
    signs + notarizes automatically (needs an Apple Developer ID):
      export CODESIGN_ID="Developer ID Application: YOUR NAME (TEAMID)"
      export AC_APPLE_ID=you@example.com AC_TEAM_ID=TEAMID AC_PASSWORD=APP-SPECIFIC-PW
      bash desktop/build.sh        # → signed, notarized, stapled dist/Turing Agents.app + .dmg
  • For agent execution + MDLP live runner, the user installs Claude Code (`claude`).
NEXT
