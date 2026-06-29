"""StoresConfig.load() — the default config the CLI/app use: mdlp.toml (brew-scaled) ->
env -> embedded floor."""
from mdlp.stores.config import StoresConfig

_ROLES = ("truth", "state", "vector", "graph", "cache", "artifact")


def _clear_env(monkeypatch):
    for r in _ROLES:
        monkeypatch.delenv(f"MDLP_STORE_{r.upper()}", raising=False)


def test_load_defaults_to_embedded_floor(tmp_path, monkeypatch):
    monkeypatch.setenv("TURING_HOME", str(tmp_path))   # no mdlp.toml present
    _clear_env(monkeypatch)
    c = StoresConfig.load()
    assert all(getattr(c, r).backend == "embedded" for r in _ROLES)   # app always opens


def test_load_scales_truth_to_brew_postgres_via_toml(tmp_path, monkeypatch):
    monkeypatch.setenv("TURING_HOME", str(tmp_path))
    _clear_env(monkeypatch)
    (tmp_path / "mdlp.toml").write_text('[stores]\ntruth = "postgresql://localhost/mdlp"\n')
    c = StoresConfig.load()
    assert c.truth.backend == "postgresql"            # scaled to the brew service
    assert c.truth.dsn == "postgresql://localhost/mdlp"
    assert c.state.backend == "embedded"              # every other role stays embedded


def test_load_falls_back_to_env_without_toml(tmp_path, monkeypatch):
    monkeypatch.setenv("TURING_HOME", str(tmp_path))
    _clear_env(monkeypatch)
    monkeypatch.setenv("MDLP_STORE_CACHE", "redis://localhost:6379/0")
    c = StoresConfig.load()
    assert c.cache.backend == "redis" and c.truth.backend == "embedded"
