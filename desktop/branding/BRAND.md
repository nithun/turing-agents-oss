# Turing Agents — Brand Assets

Palette **04 · Daylight**. Mark concept: a geometric **"T"** whose stem loops
into a self-referential ring — a flywheel signalling self-evolution — with a
single green node (the agent on the wheel).

## Colors
| Role | Hex |
|---|---|
| Brand / primary | `#2F6BFF` |
| Wordmark secondary (grey) | `#5B6677` |
| Accent node (green) | `#1A7F37` |
| Icon tile (light) | `#FFFFFF` → `#EEF1F6` |
| On-dark surface | `#0B0E14` → `#11151C` |
| On-dark text | `#E6E9EF` |

Dark-tile variant of the mark (for in-app dark UI): mark `#FFFFFF`, node `#3FB950`.

## Typeface
**Montserrat** — `700` for "TURING", `400` (wide tracking) for "AGENTS".
Wordmark is stacked: TURING over centered, letter-spaced A G E N T S.

## Files
| File | Use |
|---|---|
| `icon-1024.png` | macOS app-icon master (squircle baked in, 1024×1024) |
| `icon.svg` | Vector source of the app icon |
| `icon-mark-1024.png` / `icon-mark.svg` | Transparent monogram, full-bleed (in-app, favicons) |
| `icon-mark-white-1024.png` / `icon-mark-white.svg` | Monogram for dark backgrounds |
| `wordmark-color.png` | Stacked wordmark, brand color (light backgrounds) |
| `wordmark-white.png` | Wordmark for dark backgrounds |
| `wordmark-dark.png` | Near-black wordmark for light backgrounds |
| `lockup-horizontal-color.png` | Icon + wordmark, horizontal (README header) |
| `make-iconset.sh` | Builds `AppIcon.icns` from the master (macOS) |

## Build the macOS icon (closes gap D)
```bash
cp icon-1024.png ../desktop/icon.png   # if you keep a copy there
cd assets && ./make-iconset.sh         # → AppIcon.icns
```
Then wire `setup_py2app.py`: `"iconfile": "desktop/AppIcon.icns"` and set
`CFBundleIconFile = "AppIcon"` in the plist.

All PNGs have transparent backgrounds except the icon master (opaque squircle).
The mark stays legible to 16px — verified.
