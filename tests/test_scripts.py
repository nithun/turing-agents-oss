"""Tests for the bash daemon guards (kill-switches, recursion guards)."""
import os
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def test_conduct_sh_respects_fleet_disabled(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    (home / "DISABLED").touch()
    r = subprocess.run(["bash", str(REPO / "app" / "scripts" / "conduct.sh")],
                       capture_output=True, text=True,
                       env={**os.environ, "TURING_HOME": str(home)})
    assert r.returncode == 0
    assert "DISABLED" in r.stdout


def test_evolve_sh_recursion_guard(tmp_path):
    # run a copy in a temp project so we never touch the real repo
    proj = tmp_path / "proj" / "scripts"
    proj.mkdir(parents=True)
    dst = proj / "evolve.sh"
    dst.write_text((REPO / "scripts" / "evolve.sh").read_text())
    dst.chmod(0o755)
    r = subprocess.run(["bash", str(dst)], capture_output=True, text=True,
                       env={**os.environ, "COWORK_DAEMON": "1"})
    assert r.returncode == 0
    assert "recursion guard" in r.stdout


def test_install_conductor_remove_is_safe(tmp_path):
    # --remove must succeed even when nothing is installed
    r = subprocess.run(["bash", str(REPO / "app" / "scripts" / "install-conductor.sh"), "--remove"],
                       capture_output=True, text=True,
                       env={**os.environ, "TURING_HOME": str(tmp_path / "h")})
    assert r.returncode == 0
