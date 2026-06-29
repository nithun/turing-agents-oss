"""Backend selection + connection config for the data layer.

A config selects, per role, which backend to wire and how to connect. You can mix
tiers freely — e.g. Postgres truth + Mongo state + networkx graph — and adopt heavy
stores one role at a time. Pure stdlib (tomllib is stdlib on 3.11+; falls back to a
dict/env loader otherwise).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any


def _load_toml_minimal(path: str) -> dict[str, Any]:
    """A tiny stdlib TOML reader for the mdlp.toml subset `setup-stores.sh` writes
    (used only when `tomllib` is absent — i.e. Python 3.10). Supports `#` comments,
    dotted table headers (`[stores]`, `[stores.truth]`), and `key = value` where value
    is a quoted string, bool, int, float, or bare string. Not a general TOML parser."""
    root: dict[str, Any] = {}
    cur = root
    with open(path, "r", encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("[") and line.endswith("]"):
                cur = root
                for part in line[1:-1].strip().split("."):
                    cur = cur.setdefault(part.strip(), {})
                continue
            if "=" not in line:
                continue
            key, _, val = line.partition("=")
            key, val = key.strip(), val.strip()
            if "#" in val and not (val.startswith('"') or val.startswith("'")):
                val = val.split("#", 1)[0].strip()
            if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                parsed: Any = val[1:-1]
            elif val.lower() in ("true", "false"):
                parsed = val.lower() == "true"
            else:
                try:
                    parsed = int(val)
                except ValueError:
                    try:
                        parsed = float(val)
                    except ValueError:
                        parsed = val
            cur[key] = parsed
    return root


@dataclass
class RoleConfig:
    backend: str                      # "embedded"/"sqlite"/"postgres"/"mongo"/"qdrant"/"pgvector"/"neo4j"/"redis"/"s3"
    dsn: str = ""                     # connection string / URL
    options: dict[str, Any] = field(default_factory=dict)


@dataclass
class StoresConfig:
    truth: RoleConfig
    state: RoleConfig
    vector: RoleConfig
    graph: RoleConfig
    cache: RoleConfig
    artifact: RoleConfig

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "StoresConfig":
        def role(name: str, default_backend: str) -> RoleConfig:
            v = d.get(name, default_backend)
            if isinstance(v, str):
                if "://" in v:                       # "postgres://...", "redis://...", "s3://bucket"
                    scheme = v.split("://", 1)[0]
                    alias = {"mongodb": "mongo", "minio": "s3"}.get(scheme, scheme)
                    return RoleConfig(backend=alias, dsn=v)
                return RoleConfig(backend=v)
            return RoleConfig(
                backend=v["backend"],
                dsn=v.get("dsn", ""),
                options=v.get("options", {}),
            )

        # Embedded-tier defaults (M0, zero infra): unset roles run on the stdlib backend.
        # Adopt a heavy backend one role at a time by naming it (string DSN or {backend} dict).
        return StoresConfig(
            truth=role("truth", "embedded"),
            state=role("state", "embedded"),
            vector=role("vector", "embedded"),
            graph=role("graph", "embedded"),
            cache=role("cache", "embedded"),
            artifact=role("artifact", "embedded"),
        )

    @staticmethod
    def from_toml(path: str) -> "StoresConfig":
        try:
            import tomllib  # py3.11+
            with open(path, "rb") as fh:
                data = tomllib.load(fh)
        except ModuleNotFoundError:
            data = _load_toml_minimal(path)   # py3.10 fallback (mdlp.toml subset)
        return StoresConfig.from_dict(data.get("stores", data))

    @staticmethod
    def from_env(prefix: str = "MDLP_STORE_") -> "StoresConfig":
        """Read MDLP_STORE_TRUTH=postgres://... etc. Unset roles default to embedded."""
        return StoresConfig.from_dict(
            {
                role: os.environ[f"{prefix}{role.upper()}"]
                for role in ("truth", "state", "vector", "graph", "cache", "artifact")
                if f"{prefix}{role.upper()}" in os.environ
            }
        )

    @staticmethod
    def load() -> "StoresConfig":
        """The default store config the CLI and the desktop app use, in precedence order:

          1. `~/.turing-agents/mdlp.toml` (where `mdlp/setup-stores.sh` writes scaled-role
             DSNs, e.g. truth -> brew PostgreSQL) — any role it omits stays embedded;
          2. `MDLP_STORE_*` env vars;
          3. all-embedded (zero-infra floor — so the app always opens).
        """
        home = os.environ.get("TURING_HOME") or os.path.expanduser("~/.turing-agents")
        toml = os.path.join(home, "mdlp.toml")
        if os.path.exists(toml):
            try:
                return StoresConfig.from_toml(toml)
            except Exception:
                pass                       # bad/old TOML or no tomllib -> fall through
        return StoresConfig.from_env()     # unset roles -> embedded

    @staticmethod
    def full(
        *,
        postgres: str = "postgresql://localhost/mdlp",
        mongo: str = "mongodb://localhost:27017/mdlp",
        vector: str = "qdrant://localhost:6333",
        neo4j: str = "neo4j://localhost:7687",
        redis: str = "redis://localhost:6379/0",
        s3: str = "s3://mdlp-artifacts",
    ) -> "StoresConfig":
        """Convenience constructor for the complete 5-store hybrid + artifact store."""
        return StoresConfig.from_dict(
            {
                "truth": postgres,
                "state": mongo,
                "vector": vector,
                "graph": neo4j,
                "cache": redis,
                "artifact": s3,
            }
        )
