"""Store provisioning helpers — detect what's installed/running, and shape the status the
desktop app's "Stores" view renders. Pure stdlib (socket probe + brew query); no DB driver
needed just to report status. Installation itself is done by ``mdlp/setup-stores.sh`` (brew);
this module is the read-only counterpart so the app and the script never duplicate probing.
"""
from __future__ import annotations

import os
import shutil
import socket
import subprocess
from dataclasses import dataclass

from .config import StoresConfig


@dataclass(frozen=True)
class RoleSpec:
    role: str          # truth/state/vector/graph/cache
    label: str         # human name of the full-tier service
    formula: str       # Homebrew formula
    port: int          # default localhost port (the "is it running" probe)
    default_dsn: str   # DSN setup-stores.sh writes
    purpose: str       # one-line role description


# The full 5-store hybrid, in pipeline order. The embedded tier is the floor; these are the
# opt-in scaled backends `setup-stores.sh` installs. The reported backend comes from the
# resolved StoresConfig (the DSN scheme), not from here.
ROLE_SPECS: tuple[RoleSpec, ...] = (
    RoleSpec("truth", "PostgreSQL", "postgresql@17", 5432,
             "postgresql://localhost/mdlp", "canonical ledger (source of truth)"),
    RoleSpec("state", "MongoDB", "mongodb-community", 27017,
             "mongodb://localhost:27017/mdlp", "inferred competence states P(S)"),
    RoleSpec("vector", "Postgres (pgvector)", "pgvector", 5432,
             "pgvector://localhost/mdlp", "semantic recall / clustering"),
    RoleSpec("graph", "Neo4j", "neo4j", 7687,
             "neo4j://neo4j@localhost:7687", "competence-pathway graph"),
    RoleSpec("cache", "Redis", "redis", 6379,
             "redis://localhost:6379/0", "hot layer / cache"),
)
SPEC_BY_ROLE = {s.role: s for s in ROLE_SPECS}

# The reported label / probe-port / formula come from the RESOLVED backend (the DSN scheme),
# not the role's default spec — so e.g. a vector role pointed at pgvector reports Postgres,
# probes the Postgres port, and checks the pgvector formula (not Qdrant on 6333).
_BACKEND_LABEL = {
    "postgresql": "PostgreSQL", "postgres": "PostgreSQL", "mongo": "MongoDB",
    "qdrant": "Qdrant", "pgvector": "Postgres (pgvector)", "neo4j": "Neo4j",
    "redis": "Redis", "sqlite": "SQLite",
}
_BACKEND_PORT = {
    "postgresql": 5432, "postgres": 5432, "pgvector": 5432, "mongo": 27017,
    "qdrant": 6333, "neo4j": 7687, "redis": 6379,
}
_BACKEND_FORMULA = {
    "postgresql": "postgresql", "postgres": "postgresql", "pgvector": "pgvector",
    "mongo": "mongodb-community", "qdrant": "qdrant", "neo4j": "neo4j", "redis": "redis",
}


def _dsn_port(dsn: str, default: int) -> int:
    """Pull the ``:PORT`` from a DSN's ``scheme://host:port`` authority, else ``default``."""
    import re
    m = re.search(r"://[^/@]*@?[^/:]*:(\d+)", dsn or "")
    return int(m.group(1)) if m else default


def port_open(port: int, host: str = "127.0.0.1", timeout: float = 0.4) -> bool:
    """True if something is listening on host:port (the authoritative 'is it running' signal)."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _brew_formulae() -> set[str]:
    """Installed brew formulae (one fast subprocess). Empty set if brew is absent/errors."""
    if not shutil.which("brew"):
        return set()
    try:
        out = subprocess.run(["brew", "list", "--formula"], capture_output=True,
                             text=True, timeout=8)
        return {line.strip() for line in out.stdout.split() if line.strip()}
    except (OSError, subprocess.SubprocessError):
        return set()


def detect_status() -> dict:
    """Per-role store status for the UI: configured backend, whether the service is installed
    (brew) and running (port), and the effective DSN. Reads the same StoresConfig.load() the
    CLI uses, so it reflects ~/.turing-agents/mdlp.toml → env → embedded."""
    cfg = StoresConfig.load()
    formulae = _brew_formulae()
    home = os.environ.get("TURING_HOME") or os.path.expanduser("~/.turing-agents")
    roles = []
    for spec in ROLE_SPECS:
        rc = getattr(cfg, spec.role)
        scaled = rc.backend != "embedded"
        # label / probe-port / formula follow the RESOLVED backend, not the default spec
        label = _BACKEND_LABEL.get(rc.backend, spec.label) if scaled else spec.label
        formula = _BACKEND_FORMULA.get(rc.backend, spec.formula)
        probe_port = _dsn_port(rc.dsn, _BACKEND_PORT.get(rc.backend, spec.port)) if scaled else spec.port
        running = port_open(probe_port) if scaled else False
        # match version-stripped on BOTH sides: brew lists "postgresql@17" but the backend
        # formula is "postgresql" — compare bases so either form matches.
        base = formula.split("@", 1)[0]
        installed = any(f == formula or f.split("@", 1)[0] == base for f in formulae)
        roles.append({
            "role": spec.role,
            "label": label,
            "purpose": spec.purpose,
            "formula": formula,
            "port": probe_port,
            "backend": rc.backend,                       # "embedded" or the scaled alias
            "scaled": scaled,
            "configured": scaled,                        # an explicit DSN points it off embedded
            "dsn": rc.dsn or (spec.default_dsn if scaled else ""),
            "default_dsn": spec.default_dsn,
            "installed": installed,
            "running": running,
        })
    return {
        "available": True,
        "brew": bool(shutil.which("brew")),
        "home": home,
        "toml": os.path.join(home, "mdlp.toml"),
        "roles": roles,
    }
