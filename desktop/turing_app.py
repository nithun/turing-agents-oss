"""Turing Agents — native macOS desktop app (pywebview shell over the same engine).

"One more surface over the same engine" — NOT a rewrite. This wraps `app/core/serve.py`
**in-process** (no separate sidecar binary, no Rust, no build step): it starts the stdlib
dashboard server on a free 127.0.0.1 port in a daemon thread, waits for health, then opens
a native macOS WKWebView window on the live dashboard. SSE live-push and the POST board API
work unchanged — it is the exact same `dashboard.html` the browser `turing serve` serves.

  Run:    python -m desktop            (or: python desktop/turing_app.py)
  Needs:  pip install pywebview        (pure Python; uses the system WKWebView on macOS)

Why pywebview (not Tauri) for this build: it needs no Rust toolchain and no PyInstaller
sidecar, so it builds and runs today and keeps the project's pure-Python ethos. Tauri
remains the documented path for a SIGNED, notarized distributable — see README.md.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path


def _app_core() -> Path:
    """Locate app/core whether running from source OR from inside a packaged .app.

    py2app copies `app/core/` into the bundle's Resources and sets RESOURCEPATH; from
    source it's two levels up from this file."""
    rp = os.environ.get("RESOURCEPATH")
    if rp and (Path(rp) / "app" / "core" / "serve.py").exists():
        return Path(rp) / "app" / "core"
    return Path(__file__).resolve().parents[1] / "app" / "core"


_CORE = _app_core()
if str(_CORE) not in sys.path:
    sys.path.insert(0, str(_CORE))

import serve as _serve  # noqa: E402  (the same engine the browser `turing serve` uses)

WINDOW_TITLE = "Turing Agents"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server(port: int | None = None):
    """Start the stdlib dashboard server in-process on 127.0.0.1. Returns (httpd, url)."""
    port = port or _free_port()
    httpd = _serve.make_server(port)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{port}/"


def _wait_ready(url: str, timeout: float = 6.0) -> bool:
    import urllib.request
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as r:
                if r.status == 200:
                    return True
        except OSError:
            time.sleep(0.05)
    return False


def _repo_root() -> Path:
    """Repo root where mdlp/ lives — from source OR inside a packaged .app (RESOURCEPATH)."""
    rp = os.environ.get("RESOURCEPATH")
    if rp and (Path(rp) / "mdlp").exists():
        return Path(rp)
    return Path(__file__).resolve().parents[1]


def _turing_home() -> Path:
    return Path(os.environ.get("TURING_HOME") or os.path.expanduser("~/.turing-agents"))


def auto_provision_stores() -> None:
    """Bring the full MDLP 5-store hybrid online via Homebrew on launch — SILENTLY.

    Designed to run in a background daemon thread so the window opens instantly on the
    embedded floor while databases install behind it. Properties that keep "silent" safe:
      • idempotent — setup-stores.sh only installs what's missing;
      • non-blocking — never gates the UI;
      • guarded — skips if `TURING_NO_AUTO_PROVISION` is set, if `~/.turing-agents/
        .no-auto-provision` exists, or if Homebrew isn't installed;
      • logged — all output appends to `~/.turing-agents/provision.log` (shown in the
        Stores view), and a brew-installed local service is undoable (`brew services stop`).
      • SELF-HEALING — a role that is configured (scaled) but not reachable on its port is
        reconciled too, so config that `brew upgrade` wiped (e.g. Neo4j's bolt port, which
        lives in the version-pinned Cellar conf) is re-applied on the next launch with no
        manual step. setup-stores.sh re-asserts the port FROM the existing mdlp.toml, so the
        custom port is restored, not the default.
    Already-running roles are left untouched.
    """
    root = _repo_root()
    script = root / "mdlp" / "setup-stores.sh"
    home = _turing_home()
    if os.environ.get("TURING_NO_AUTO_PROVISION") or (home / ".no-auto-provision").exists():
        return
    if not script.exists() or not shutil.which("brew"):
        return
    try:
        out = subprocess.run([sys.executable, "-m", "mdlp.cli", "stores", "--json"],
                             cwd=str(root / "mdlp"), capture_output=True, text=True, timeout=25)
        status = json.loads(out.stdout) if out.returncode == 0 and out.stdout.strip() else {}
    except (OSError, subprocess.SubprocessError, ValueError):
        status = {}
    roles = status.get("roles", [])
    missing = [r["role"] for r in roles if not r.get("running") and not r.get("scaled")]
    # scaled but not reachable on its port = drifted (e.g. brew upgrade wiped Neo4j's bolt
    # port, or the service is stopped) -> reconcile it: setup-stores.sh re-applies the port
    # from mdlp.toml and restarts. This is the self-heal that replaces re-running by hand.
    drifted = [r["role"] for r in roles if not r.get("running") and r.get("scaled")]
    need = missing + drifted
    if roles and not need:
        return                              # all configured stores reachable — nothing to do
    targets = need or ["all"]               # no status -> let the idempotent script decide
    home.mkdir(parents=True, exist_ok=True)
    log = home / "provision.log"
    try:
        with open(log, "ab") as lf:
            lf.write(f"\n=== desktop auto-provision {targets} ===\n".encode())
            lf.flush()
            subprocess.run(["bash", str(script), *targets], cwd=str(root),
                           stdout=lf, stderr=subprocess.STDOUT, timeout=1800)
    except (OSError, subprocess.SubprocessError):
        pass


def system_theme() -> str:
    """The macOS system appearance: 'dark' or 'light'."""
    try:
        out = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"],
                             capture_output=True, text=True, timeout=2)
        return "dark" if "Dark" in out.stdout else "light"
    except (OSError, subprocess.SubprocessError):
        return "dark"


def _install_macos_window_behavior(window, httpd):
    """macOS-standard lifecycle: the red button KEEPS the app running (the local server + the
    fleet keep working) instead of quitting; Quit is explicit.

    Why it's shaped this way: pywebview routes BOTH the red button and Cmd-Q through one shared
    cancel hook, so cancelling the close also blocks Cmd-Q. To stay SAFE (never un-quittable,
    never a stranded window) without depending on fragile cocoa internals:
      • red button -> MINIMIZE (app + server stay up; a minimized window always restores from
        the Dock — no fragile reopen hook needed);
      • a guaranteed app-menu "Quit Turing Agents" (os._exit) that can NEVER be blocked;
      • best-effort: override the cocoa AppDelegate so Cmd-Q also quits (if pyobjc honors it).
    Returns the menu list for webview.start().
    """
    def _quit():
        try:
            httpd.shutdown()
        except Exception:
            pass
        os._exit(0)                                  # unconditional — cannot be blocked

    try:
        from webview.menu import Menu, MenuAction
        menu = [Menu("Turing Agents", [MenuAction("Quit Turing Agents", _quit)])]
    except Exception:
        menu = []

    # red button -> minimize instead of close (cancel the close, keep the process alive)
    def _on_closing():
        try:
            window.minimize()
            return False
        except Exception:
            return True                              # if minimize fails, allow close (stay quittable)
    try:
        window.events.closing += _on_closing
    except Exception:
        pass

    # best-effort: make Cmd-Q / app-menu Quit terminate even though the close hook cancels
    try:
        import AppKit
        from webview.platforms.cocoa import BrowserView
        def _should_terminate(self, app):
            return AppKit.NSTerminateNow
        BrowserView.AppDelegate.applicationShouldTerminate_ = _should_terminate
    except Exception:
        pass
    return menu


def main() -> int:
    httpd, url = start_server()
    if not _wait_ready(url):
        print("error: the dashboard server did not come up", file=sys.stderr)
        return 1
    try:
        import webview  # pywebview
    except ImportError:
        print("pywebview is not installed — run:  pip install pywebview", file=sys.stderr)
        print(f"meanwhile the dashboard is live at {url} (open it in a browser).", file=sys.stderr)
        return 2
    class _Api:
        """Exposed to the dashboard JS as window.pywebview.api — a native folder picker
        so 'Add project → Browse…' opens a real macOS dialog."""
        window = None

        def pick_folder(self):
            try:
                res = self.window.create_file_dialog(webview.FOLDER_DIALOG)
                return res[0] if res else ""
            except Exception:
                return ""

    api = _Api()
    window = webview.create_window(WINDOW_TITLE, url, js_api=api,
                                   width=1180, height=820, min_size=(860, 600))
    api.window = window

    def _sync_theme():
        # match the macOS system appearance — set the SAME data-theme the SPA's toggle uses,
        # so we get native light/dark without forking dashboard.html.
        try:
            window.evaluate_js(f"document.documentElement.dataset.theme='{system_theme()}'")
        except Exception:
            pass

    try:
        window.events.loaded += _sync_theme      # re-sync on every (re)load
    except Exception:
        pass
    # silently bring the MDLP store tier online in the background — window opens immediately
    # on the embedded floor while any missing databases install behind it (guarded + idempotent).
    # macOS-standard: red button keeps the app running (minimize); Quit is explicit.
    menu = _install_macos_window_behavior(window, httpd)
    threading.Thread(target=auto_provision_stores, daemon=True).start()
    try:
        webview.start(menu=menu)        # blocks on the native GUI loop until the app quits
    finally:
        httpd.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
