"""Bundle Turing Agents into a standalone macOS `.app` with py2app.

    pip install py2app pywebview
    pip install -e ./mdlp                # if you want MDLP bundled (embedded tier)
    python desktop/setup_py2app.py py2app    # -> dist/Turing Agents.app

The bundle is self-contained — its own Python runtime + the control-plane engine
(`app/core/serve.py`, `turing_core.py`, `dashboard.html`) + the framework template
(`.claude/agents`, `scripts`, `CLAUDE.md`) + the MDLP package (embedded, zero-infra) when
installed. No database, no Docker. (Executing/evolving agents calls the `claude` CLI, which
the user installs separately — see desktop/README.md.)

For a SIGNED, notarized app to share with others, see desktop/build.sh / README.md.
"""
import sys
from pathlib import Path

from setuptools import setup

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = Path(__file__).resolve().parent      # py2app runs from the repo root, so the app
                                               # entry script must be ABSOLUTE, not relative
# single-source the version from the repo's VERSION file (no more hardcoded drift)
_VER_RAW = (ROOT / "VERSION").read_text().strip() if (ROOT / "VERSION").exists() else "0.0.0"
_VER = _VER_RAW.split("-")[0] or "0.0.0"        # CFBundleShortVersionString must be numeric


def _tree(rel):
    """Collect a directory into py2app data_files entries, preserving structure."""
    base = ROOT / rel
    groups = {}
    if not base.exists():
        return []
    for p in base.rglob("*"):
        if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".pyc"):
            dest = str(p.parent.relative_to(ROOT))
            groups.setdefault(dest, []).append(str(p))
    return list(groups.items())


# the dashboard engine (required) — serve.py + turing_core.py + the SPA, co-located
DATA = [("app/core", [str(ROOT / "app/core/serve.py"),
                      str(ROOT / "app/core/turing_core.py"),
                      str(ROOT / "app/core/dashboard.html")])]
# the framework template (so the app can scaffold/manage projects) + top-level docs
for rel in (".claude/agents", "scripts"):
    DATA += _tree(rel)
DATA += [(".", [str(ROOT / f)]) for f in ("CLAUDE.md", "WORKFLOW.md", "VERSION") if (ROOT / f).exists()]
# MDLP "scale a role" helpers so the app can promote a store to a native/Docker service
DATA += [("mdlp", [str(ROOT / f)]) for f in ("mdlp/setup-stores.sh", "mdlp/docker-compose.yml")
         if (ROOT / f).exists()]

PACKAGES = ["webview"]                      # pywebview (the native window)
if (ROOT / "mdlp" / "mdlp").exists():
    PACKAGES.append("mdlp")                 # bundle MDLP (embedded tier) if installed

# The full-tier DB drivers ship NATIVE dylibs that py2app/macholib can't relocate
# (e.g. psycopg's libkrb5support → "Mach-O header too large to relocate"). The bundle is
# the zero-infra EMBEDDED tier; a user who scales a store installs the driver into their own
# Python (setup-stores.sh). So exclude them so the .app actually builds.
EXCLUDES = ["psycopg", "psycopg_binary", "psycopg2", "pymongo", "bson",
            "qdrant_client", "neo4j", "redis"]

setup(
    name="Turing Agents",
    app=[str(DESKTOP / "turing_app.py")],
    data_files=DATA,
    options={
        "py2app": {
            "argv_emulation": False,
            "packages": PACKAGES,
            "excludes": EXCLUDES,
            "includes": ["webview"],
            "iconfile": str(DESKTOP / "AppIcon.icns"),   # the Turing Agents app icon
            "plist": {
                "CFBundleName": "Turing Agents",
                "CFBundleDisplayName": "Turing Agents",
                "CFBundleIdentifier": "com.turing-agents.desktop",
                # a bundled app doesn't inherit the shell locale → Python defaults to ASCII and
                # read_text() crashes on the non-ASCII in dashboard.html/memory. Force UTF-8 mode
                # for the whole app (Launch Services honors LSEnvironment on open/double-click).
                "LSEnvironment": {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
                "CFBundleShortVersionString": _VER,
                "CFBundleVersion": _VER_RAW,
                "CFBundleIconFile": "AppIcon",
                "NSHighResolutionCapable": True,
                "LSUIElement": False,        # show in the Dock (a real app window)
                "LSMinimumSystemVersion": "12.0",
            },
        }
    },
    setup_requires=["py2app"],
)

if __name__ == "__main__" and "py2app" not in sys.argv:
    print("usage: python desktop/setup_py2app.py py2app", file=sys.stderr)
