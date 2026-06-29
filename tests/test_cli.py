"""End-to-end tests of the `turing` CLI (real subprocess, isolated home)."""


def test_register_and_list(run_cli, make_project):
    p = make_project()
    r = run_cli("register", p["path"])
    assert r.returncode == 0 and "egistered" in r.stdout
    r = run_cli("list")
    assert p["name"] in r.stdout


def test_register_rejects_non_repo(run_cli, tmp_path):
    bad = tmp_path / "empty"
    bad.mkdir()
    r = run_cli("register", str(bad))
    assert r.returncode == 1 and "Not a Turing Agents project" in r.stderr


def test_status_and_conduct(run_cli, make_project):
    p = make_project()
    run_cli("register", p["path"])
    r = run_cli("status")
    assert p["name"] in r.stdout
    r = run_cli("conduct")
    assert "fleet tick" in r.stdout and "status-only" in r.stdout


def test_pause_resume_via_cli(run_cli, make_project):
    p = make_project()
    run_cli("register", p["path"])
    assert "paused" in run_cli("pause", p["name"]).stdout
    assert "resumed" in run_cli("resume", p["name"]).stdout


def test_dashboard(run_cli, make_project):
    run_cli("register", make_project()["path"])
    r = run_cli("dashboard")
    assert "dashboard:" in r.stdout
    assert (run_cli.home / "dashboard.html").exists()


def test_unknown_project(run_cli):
    r = run_cli("evolve", "ghost")
    assert r.returncode == 1 and "not found" in r.stderr


def test_dispatch_subcommand_exists(run_cli):
    """The `dispatch <name>` subcommand is wired (resolves the project before any spawn).
    On an unknown project it reports not-found — proving the subcommand parses without
    ever invoking the claude CLI."""
    r = run_cli("dispatch", "ghost")
    assert r.returncode == 1 and "not found" in r.stderr
