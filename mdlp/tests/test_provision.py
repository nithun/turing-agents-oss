"""Store detection (`provision.detect_status`) — the read-only status the desktop app's
Stores view renders. Probes are monkeypatched so tests touch no real brew/ports."""
from mdlp.stores import provision

_ROLES = ("truth", "state", "vector", "graph", "cache", "artifact")


def _clear_env(monkeypatch):
    for r in _ROLES:
        monkeypatch.delenv(f"MDLP_STORE_{r.upper()}", raising=False)


def test_port_open_false_on_unused_port():
    assert provision.port_open(1) is False           # nothing listens on :1


def test_detect_status_all_embedded_floor(tmp_path, monkeypatch):
    monkeypatch.setenv("TURING_HOME", str(tmp_path))  # no mdlp.toml
    _clear_env(monkeypatch)
    monkeypatch.setattr(provision, "_brew_formulae", lambda: set())
    monkeypatch.setattr(provision, "port_open", lambda *a, **k: False)
    s = provision.detect_status()
    assert s["available"] is True
    assert [r["role"] for r in s["roles"]] == ["truth", "state", "vector", "graph", "cache"]
    for r in s["roles"]:
        assert r["scaled"] is False and r["installed"] is False and r["running"] is False
        assert r["dsn"] == ""                         # embedded roles report no DSN


def test_detect_status_reflects_scaled_toml(tmp_path, monkeypatch):
    monkeypatch.setenv("TURING_HOME", str(tmp_path))
    _clear_env(monkeypatch)
    (tmp_path / "mdlp.toml").write_text('[stores]\ntruth = "postgresql://localhost/mdlp"\n')
    monkeypatch.setattr(provision, "_brew_formulae", lambda: {"postgresql@17"})
    monkeypatch.setattr(provision, "port_open", lambda port, **k: port == 5432)
    s = provision.detect_status()
    truth = next(r for r in s["roles"] if r["role"] == "truth")
    assert truth["scaled"] is True and truth["installed"] is True and truth["running"] is True
    assert truth["backend"] == "postgresql" and truth["dsn"] == "postgresql://localhost/mdlp"
    state = next(r for r in s["roles"] if r["role"] == "state")
    assert state["scaled"] is False                   # untouched roles stay embedded
