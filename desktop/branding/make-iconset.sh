#!/usr/bin/env bash
# Build AppIcon.icns for Turing Agents from the 1024 master.
# Usage: ./make-iconset.sh  (run from the assets/ folder, macOS only)
set -euo pipefail

SRC="icon-1024.png"
OUT_ICNS="AppIcon.icns"
SET="AppIcon.iconset"

rm -rf "$SET" && mkdir "$SET"
for s in 16 32 128 256 512; do
  sips -z $s $s         "$SRC" --out "$SET/icon_${s}x${s}.png"     >/dev/null
  sips -z $((s*2)) $((s*2)) "$SRC" --out "$SET/icon_${s}x${s}@2x.png" >/dev/null
done
# 1024 master doubles as 512@2x
cp "$SRC" "$SET/icon_512x512@2x.png"

iconutil -c icns "$SET" -o "$OUT_ICNS"
echo "Wrote $OUT_ICNS"

# Then in setup_py2app.py:
#   "iconfile": "desktop/AppIcon.icns"
# and in the plist: CFBundleIconFile = "AppIcon"
