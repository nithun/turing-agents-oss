"""The desktop app — verifies the in-process server bootstrap (the part that doesn't
need a GUI). The native window itself is confirmed by the user with `python -m desktop`."""
import builtins
import sys
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import turing_core  # noqa: E402
from desktop import turing_app  # noqa: E402


def test_free_port_is_usable():
    assert 1024 < turing_app._free_port() < 65536


def test_in_process_server_serves_the_live_dashboard(turing_home, make_project):
    turing_core.register(make_project()["path"])
    httpd, url = turing_app.start_server()
    try:
        assert turing_app._wait_ready(url, timeout=6)
        with urllib.request.urlopen(url + "api/model", timeout=3) as r:
            assert r.status == 200            # the same engine the browser turing serve uses
        with urllib.request.urlopen(url, timeout=3) as r:
            html = r.read().decode()
            assert "renderShell" in html and "/*__MODEL__*/null" not in html
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_desktop_window_receives_every_ui_feature(turing_home, make_project):
    """The window loads the SAME dashboard.html as the browser, so it has full parity:
    all 12 views + the command palette + detail drawers + SSE + board actions + themes."""
    turing_core.register(make_project()["path"])
    httpd, url = turing_app.start_server()
    try:
        assert turing_app._wait_ready(url, timeout=6)
        with urllib.request.urlopen(url, timeout=3) as r:
            html = r.read().decode()
        for view in ("viewBoard", "viewMytasks", "viewProjects", "viewAgents", "viewSquads",
                     "viewAutopilots", "viewUsage", "viewRuntimes", "viewStores", "viewSkills",
                     "viewActivity", "viewSettings"):
            assert f"function {view}" in html, f"missing view: {view}"
        assert "openPalette" in html           # ⌘K command palette
        assert "openDrawer" in html            # task/agent detail drawers
        assert "EventSource" in html           # SSE live updates
        assert "/api/task/move" in html        # board move/assign actions
        assert "data-theme" in html            # light/dark themes
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_system_theme_returns_dark_or_light():
    assert turing_app.system_theme() in ("dark", "light")


def test_packaging_wires_icon_and_single_sourced_version():
    """The .app build references the icon and reads the version from VERSION — gap D closed."""
    repo = Path(turing_app.__file__).resolve().parents[1]
    assert (repo / "desktop" / "AppIcon.icns").exists()         # icon asset present
    setup = (repo / "desktop" / "setup_py2app.py").read_text()
    assert "iconfile" in setup and "AppIcon.icns" in setup
    assert "CFBundleIconFile" in setup
    assert "CFBundleShortVersionString" in setup and "VERSION" in setup
    assert '"0.4.0"' not in setup                               # no hardcoded version drift


def test_auto_provision_skips_when_disabled(monkeypatch, tmp_path):
    """The silent-on-launch installer must short-circuit (no subprocess) when the user opts
    out via TURING_NO_AUTO_PROVISION — before it ever touches brew."""
    monkeypatch.setenv("TURING_HOME", str(tmp_path))
    monkeypatch.setenv("TURING_NO_AUTO_PROVISION", "1")
    ran = {"n": 0}
    monkeypatch.setattr(turing_app.subprocess, "run", lambda *a, **k: ran.__setitem__("n", ran["n"] + 1))
    turing_app.auto_provision_stores()
    assert ran["n"] == 0


def test_auto_provision_skips_without_brew(monkeypatch, tmp_path):
    """No Homebrew → no auto-install (it can't provision, so it must no-op cleanly)."""
    monkeypatch.setenv("TURING_HOME", str(tmp_path))
    monkeypatch.delenv("TURING_NO_AUTO_PROVISION", raising=False)
    monkeypatch.setattr(turing_app.shutil, "which", lambda _: None)
    ran = {"n": 0}
    monkeypatch.setattr(turing_app.subprocess, "run", lambda *a, **k: ran.__setitem__("n", ran["n"] + 1))
    turing_app.auto_provision_stores()
    assert ran["n"] == 0


def test_auto_provision_marker_file_opts_out(monkeypatch, tmp_path):
    """A `.no-auto-provision` marker in the home also disables it (a persistent opt-out)."""
    home = tmp_path / "home"; home.mkdir()
    (home / ".no-auto-provision").write_text("")
    monkeypatch.setenv("TURING_HOME", str(home))
    monkeypatch.delenv("TURING_NO_AUTO_PROVISION", raising=False)
    ran = {"n": 0}
    monkeypatch.setattr(turing_app.subprocess, "run", lambda *a, **k: ran.__setitem__("n", ran["n"] + 1))
    turing_app.auto_provision_stores()
    assert ran["n"] == 0


def test_close_minimizes_and_app_stays_quittable():
    """macOS-standard close: the red button MINIMIZES (cancels the close so the app + server
    keep running), and a guaranteed Quit menu item is always present (never un-quittable)."""
    minimized = {"n": 0}
    handlers = []

    class _Ev:
        class _C:
            def __iadd__(self, f):
                handlers.append(f); return self
        closing = _C()

    class _W:
        events = _Ev()
        def minimize(self): minimized["n"] += 1

    menu = turing_app._install_macos_window_behavior(_W(), None)
    assert handlers, "a closing handler must be installed"
    assert handlers[0]() is False          # cancels the actual close...
    assert minimized["n"] == 1             # ...by minimizing instead (app stays alive)
    if sys.platform == "darwin":
        assert len(menu) >= 1               # a guaranteed Quit menu exists (cocoa menu — macOS only)


def test_auto_provision_self_heals_a_drifted_store(monkeypatch, tmp_path):
    """SELF-HEAL: a role that is configured (scaled) but unreachable on its port — e.g. a
    `brew upgrade` wiped Neo4j's bolt port from the version-pinned Cellar conf — is reconciled
    on the next launch (setup-stores.sh re-applies the port), with no manual re-run."""
    import json
    monkeypatch.setenv("TURING_HOME", str(tmp_path))
    monkeypatch.delenv("TURING_NO_AUTO_PROVISION", raising=False)
    monkeypatch.setattr(turing_app.shutil, "which", lambda _: "/opt/homebrew/bin/brew")
    status = {"roles": [
        {"role": "truth", "running": True,  "scaled": True},
        {"role": "graph", "running": False, "scaled": True},   # drifted: configured but down
        {"role": "cache", "running": True,  "scaled": True},
    ]}
    calls = []

    class _R:
        def __init__(self, rc=0, out=""): self.returncode, self.stdout = rc, out

    def fake_run(args, **k):
        calls.append(list(args))
        return _R(0, json.dumps(status)) if "mdlp.cli" in args else _R(0, "")

    monkeypatch.setattr(turing_app.subprocess, "run", fake_run)
    turing_app.auto_provision_stores()
    heal = [c for c in calls if c and c[0] == "bash"]
    assert heal, "expected a setup-stores.sh reconcile invocation for the drifted role"
    assert "graph" in heal[0]                                   # the drifted role is targeted
    assert "truth" not in heal[0] and "cache" not in heal[0]    # healthy roles left untouched


def test_main_degrades_gracefully_without_pywebview(monkeypatch, turing_home, make_project, capsys):
    turing_core.register(make_project()["path"])
    real_import = builtins.__import__

    def fake_import(name, *a, **k):
        if name == "webview":
            raise ImportError("simulated: no pywebview")
        return real_import(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    assert turing_app.main() == 2                      # server came up, window couldn't
    assert "pywebview is not installed" in capsys.readouterr().err
