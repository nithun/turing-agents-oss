"""Add a project from the UI — the serve endpoints + the scaffold (graft framework)."""
import json
import threading
import urllib.error
import urllib.request

import serve
import turing_core


def _running(httpd):
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_address[1]}"


def _post(url, obj):
    req = urllib.request.Request(url, data=json.dumps(obj).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=5) as r:
        return r.status, json.loads(r.read().decode())


def test_register_endpoint_adds_a_framework_project(turing_home, make_project):
    httpd = serve.make_server(0)
    base = _running(httpd)
    try:
        st, r = _post(base + "/api/project/register", {"path": make_project()["path"]})
        assert st == 200 and r["ok"]
        assert list(turing_core.load_registry())          # it's in the fleet now
    finally:
        httpd.shutdown(); httpd.server_close()


def test_register_plain_folder_errors_clearly(turing_home, tmp_path):
    httpd = serve.make_server(0)
    base = _running(httpd)
    try:
        plain = tmp_path / "plain"; plain.mkdir()
        try:
            _post(base + "/api/project/register", {"path": str(plain)})
            assert False, "expected 400"
        except urllib.error.HTTPError as ex:
            assert ex.code == 400 and "Not a Turing Agents project" in ex.read().decode()
    finally:
        httpd.shutdown(); httpd.server_close()


def test_scaffold_endpoint_grafts_framework_then_registers(turing_home, tmp_path):
    httpd = serve.make_server(0)
    base = _running(httpd)
    try:
        plain = tmp_path / "newproj"; plain.mkdir()
        st, r = _post(base + "/api/project/scaffold", {"path": str(plain)})
        assert st == 200 and r["ok"]
        assert turing_core.is_turing_repo(plain)          # now a real Turing Agents project
        assert (plain / "CLAUDE.md").exists() and (plain / ".claude" / "agents").is_dir()
        assert (plain / ".claude" / "memory" / "interactions.jsonl").exists()
    finally:
        httpd.shutdown(); httpd.server_close()


def test_scaffold_seeds_clean_unprofiled_memory(turing_home, tmp_path):
    plain = tmp_path / "x"; plain.mkdir()
    turing_core.scaffold(str(plain))
    assert "UNPROFILED" in (plain / ".claude" / "memory" / "project-profile.md").read_text()
