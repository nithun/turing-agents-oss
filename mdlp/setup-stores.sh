#!/usr/bin/env bash
# setup-stores.sh — provision MDLP store roles onto NATIVE Homebrew services (no Docker), on
# DEDICATED CUSTOM PORTS so an MDLP store never collides with another service already running
# on the standard port (e.g. a pre-existing Postgres on 5432). MDLP defaults to the zero-infra
# embedded tier; this promotes one or more roles to a real database, configures it on MDLP's
# port, starts it, and writes the DSN into ~/.turing-agents/mdlp.toml. Every role you DON'T
# scale stays embedded.
#
# Idempotent and DRIFT-SAFE: a role already configured in mdlp.toml is preserved VERBATIM
# (its port AND credentials, e.g. the Neo4j password) — re-running never resets it to defaults.
#
#   bash mdlp/setup-stores.sh                 # truth -> PostgreSQL (the canonical store)
#   bash mdlp/setup-stores.sh all             # the full 5-store hybrid
#   bash mdlp/setup-stores.sh truth cache     # selected roles
#   bash mdlp/setup-stores.sh --dry-run all   # print what it WOULD do, install nothing
#   MDLP_PORT_TRUTH=5444 bash mdlp/setup-stores.sh truth   # override a fresh role's port
#
# Roles → native service (Homebrew), on MDLP's custom ports (the standard port + 1):
#   truth  -> PostgreSQL @17  :5433   (canonical ledger)
#   state  -> MongoDB         :27018  (competence states)
#   vector -> pgvector        :5433   (semantic recall — a Postgres EXTENSION; reuses truth)
#   graph  -> Neo4j (bolt)    :7688   (pathway graph; set its password — see role_hint graph)
#   cache  -> Redis           :6380   (hot layer)
#
# Installation/start only. Detection/status lives in Python (`python -m mdlp.cli stores
# --status`) so the app and this script never duplicate probing.
set -uo pipefail

HOME_DIR="${TURING_HOME:-$HOME/.turing-agents}"; mkdir -p "$HOME_DIR"
TOML="$HOME_DIR/mdlp.toml"
PY="${PYTHON:-python3}"
BP="$(brew --prefix 2>/dev/null || echo /opt/homebrew)"

DRY=0; ARGS=()
for a in "$@"; do case "$a" in --dry-run) DRY=1;; *) ARGS+=("$a");; esac; done
[ ${#ARGS[@]} -eq 0 ] && ARGS=("truth")
[ "${ARGS[0]}" = "all" ] && ARGS=(truth state vector graph cache)

# The vector role DEFAULTS to pgvector (a Postgres extension) — it reuses the truth Postgres,
# so semantic recall needs NO extra service and NO Docker. Qdrant is still supported as an
# explicit backend in mdlp.toml, but is no longer provisioned by default.
role_formula(){ case "$1" in
  truth) echo postgresql@17;; state) echo mongodb-community;; vector) echo pgvector;;
  graph) echo neo4j;;         cache) echo redis;; esac; }
role_tap(){     case "$1" in state) echo mongodb/brew;; esac; }      # mongo lives in a tap
role_service(){ case "$1" in
  truth) echo postgresql@17;; state) echo mongodb-community;; vector) echo "";;   # pgvector is an extension, not a service
  graph) echo neo4j;;         cache) echo redis;; esac; }
role_driver(){ case "$1" in
  truth) echo "psycopg[binary]>=3.1";; state) echo "pymongo>=4.6";; vector) echo "psycopg[binary]>=3.1";;
  graph) echo "neo4j>=5.0";;           cache) echo "redis>=5.0";; esac; }

# --- custom-port scheme (standard port + 1) ----------------------------------------------
role_default_port(){ case "$1" in
  truth) echo 5433;; vector) echo 5433;; state) echo 27018;; graph) echo 7688;; cache) echo 6380;; esac; }

# parse the host port from a DSN (skips any user:pass@), empty if none
dsn_port(){ local a="${1#*://}"; a="${a##*@}"; a="${a%%/*}"; case "$a" in *:*) echo "${a##*:}";; *) echo "";; esac; }
# a role's existing DSN from the toml (verbatim), or empty
toml_dsn(){ [ -f "$TOML" ] && grep -E "^$1[[:space:]]*=" "$TOML" 2>/dev/null | head -1 | sed -E 's/^[^=]*=[[:space:]]*"?//; s/"?[[:space:]]*$//'; }

# the port to CONFIGURE a service on: env MDLP_PORT_<ROLE> > existing toml DSN port > custom
# default. vector follows truth (pgvector reuses the truth Postgres).
role_port(){
  local role="$1"; [ "$role" = "vector" ] && role="truth"
  local ev; eval "ev=\${MDLP_PORT_$(printf '%s' "$role" | tr 'a-z' 'A-Z'):-}"
  [ -n "$ev" ] && { echo "$ev"; return; }
  local d; d="$(dsn_port "$(toml_dsn "$role")")"
  [ -n "$d" ] && { echo "$d"; return; }
  role_default_port "$role"
}

# the DSN to WRITE: an existing toml DSN is preserved VERBATIM (anti-drift — keeps the custom
# port AND any credentials like the Neo4j password); a NEW role gets its custom-port DSN.
role_dsn(){
  local existing; existing="$(toml_dsn "$1")"
  [ -n "$existing" ] && { echo "$existing"; return; }
  local p; p="$(role_port "$1")"
  case "$1" in
    truth)  echo "postgresql://localhost:${p}/mdlp";;
    state)  echo "mongodb://localhost:${p}/mdlp";;
    vector) echo "pgvector://localhost:${p}/mdlp";;
    graph)  echo "neo4j://neo4j@localhost:${p}";;
    cache)  echo "redis://localhost:${p}/0";; esac; }

# Honest manual-install guidance for stores plain `brew install` can't do (printed on failure).
role_hint(){ case "$1" in
  state)  echo "MongoDB's Homebrew tap is untrusted by default (Homebrew 4+). Install with:  brew trust mongodb/brew && brew install mongodb-community   — or Docker:  docker run -d -p 27018:27017 --name mdlp-mongo mongo";;
  vector) echo "pgvector is a Postgres EXTENSION built per-PG-major-version; the Homebrew bottle covers PG 17/18. If your truth Postgres is another version, build it:  git clone --branch v0.8.3 https://github.com/pgvector/pgvector && cd pgvector && make PG_CONFIG=\$(brew --prefix postgresql@17)/bin/pg_config && make install PG_CONFIG=...   then re-run. (pgvector reuses the truth Postgres — no separate service.)";;
  graph)  echo "Neo4j installed but not reachable — set its password and put it in the DSN:  cypher-shell -a neo4j://localhost:$(role_port graph) -u neo4j -p neo4j 'ALTER CURRENT USER SET PASSWORD FROM \"neo4j\" TO \"<new>\"'  then set graph = \"neo4j://neo4j:<new>@localhost:$(role_port graph)\" in $TOML.";;
  *)      echo "Install $1's service and start it, then re-run:  bash mdlp/setup-stores.sh $1";;
esac; }

# Idempotently set the service's listen port in its config (best-effort; safe to re-run).
# Exits 10 if it CHANGED the conf (caller restarts to apply), 0 if already correct/skipped.
configure_port(){
  local role="$1" port="$2" conf="" fmt=""
  case "$role" in
    truth) conf="$BP/var/postgresql@17/postgresql.conf"; fmt=pg;;
    state) conf="$BP/etc/mongod.conf"; fmt=mongo;;
    cache) conf="$BP/etc/redis.conf"; fmt=redis;;
    graph) conf="$(find "$BP" -name neo4j.conf 2>/dev/null | head -1)"; fmt=neo4j;;
    vector) return 0;;
  esac
  if [ -z "$conf" ] || [ ! -f "$conf" ]; then
    echo "    (no $role conf found — skipping port config; service uses its default port)"; return 0
  fi
  "$PY" - "$conf" "$port" "$fmt" <<'PYC'
import re, sys
conf, port, fmt = sys.argv[1], sys.argv[2], sys.argv[3]
txt = open(conf, encoding="utf-8").read(); orig = txt

def cur(pat):                       # current uncommented port value, if any
    m = re.search(pat, txt, re.M)
    return m.group(1) if m else None

if fmt == "pg":
    if cur(r'^\s*port\s*=\s*(\d+)') == port: pass            # already correct -> no-op
    elif re.search(r'(?m)^\s*#?\s*port\s*=\s*\d+', txt):
        txt = re.sub(r'(?m)^\s*#?\s*port\s*=\s*\d+.*$', f'port = {port}', txt, count=1)
    else: txt += f'\nport = {port}\n'
elif fmt == "redis":
    if cur(r'^\s*port\s+(\d+)') == port: pass
    elif re.search(r'(?m)^\s*port\s+\d+', txt):
        txt = re.sub(r'(?m)^\s*port\s+\d+.*$', f'port {port}', txt, count=1)
    else: txt += f'\nport {port}\n'
elif fmt == "mongo":   # YAML: net.port
    if cur(r'^\s*port:\s*(\d+)') == port: pass
    elif re.search(r'(?m)^\s*port:\s*\d+', txt):
        txt = re.sub(r'(?m)^(\s*)port:\s*\d+', lambda m: f'{m.group(1)}port: {port}', txt, count=1)
    elif re.search(r'(?m)^net:\s*$', txt):
        txt = re.sub(r'(?m)^net:\s*$', f'net:\n  port: {port}', txt, count=1)
    else: txt += f'\nnet:\n  port: {port}\n'
elif fmt == "neo4j":
    if cur(r'^\s*server\.bolt\.listen_address\s*=\s*:(\d+)') != port:
        for key in ("server.bolt.listen_address", "server.bolt.advertised_address"):
            if re.search(rf'(?m)^\s*#?\s*{re.escape(key)}\s*=', txt):
                txt = re.sub(rf'(?m)^\s*#?\s*{re.escape(key)}\s*=.*$', f'{key}=:{port}', txt, count=1)
            else: txt += f'\n{key}=:{port}\n'

if txt != orig:
    open(conf, "w", encoding="utf-8").write(txt)
    print(f"    set {fmt} port -> {port}"); sys.exit(10)
print(f"    {fmt} port already {port}")
PYC
}

if ! command -v brew >/dev/null 2>&1; then
  echo "Homebrew not found — install it from https://brew.sh, then re-run."; exit 1
fi

# bash 3.2 (macOS default) has no associative arrays — accumulate roles + python lines as strings.
TOUCHED=()        # roles whose store VERIFIABLY installed -> scale them (write the DSN)
FAILED=()         # roles whose install failed -> revert to embedded + print an honest hint
PY_ASSIGN=""
for role in "${ARGS[@]}"; do
  formula="$(role_formula "$role")"
  [ -z "$formula" ] && { echo "  role '$role' is unknown — skipping"; continue; }
  port="$(role_port "$role")"
  echo "==> $role  -> $formula (brew)  port $port"
  tap="$(role_tap "$role")"; svc="$(role_service "$role")"
  [ -n "$tap" ] && brew tap "$tap" >/dev/null 2>&1 || true
  if [ "$DRY" = "1" ]; then
    echo "    DRY: would brew install $formula, set its port to $port, start it, then scale $role ONLY if it verifiably installs"
    TOUCHED+=("$role"); PY_ASSIGN="${PY_ASSIGN}new[\"${role}\"] = \"$(role_dsn "$role")\"
"
    continue
  fi
  if brew list "$formula" >/dev/null 2>&1; then
    echo "    already installed"
  else
    brew install "$formula" >/dev/null 2>&1 || true
  fi
  # VERIFY before scaling — NEVER write a DSN for a store that didn't actually install
  # (a failed install used to leave the role 'configured · unreachable' forever).
  if ! brew list "$formula" >/dev/null 2>&1; then
    echo "    ✗ could not install $formula — '$role' stays EMBEDDED (not scaled)."
    echo "      ↳ $(role_hint "$role")"
    FAILED+=("$role"); continue
  fi
  # configure the service onto MDLP's custom port, then (re)start to apply it
  if [ -n "$svc" ]; then
    configure_port "$role" "$port"; changed=$?
    if [ "$changed" = "10" ]; then brew services restart "$svc" >/dev/null 2>&1 || true
    else                            brew services start   "$svc" >/dev/null 2>&1 || true; fi
  fi
  [ "$role" = "truth" ] && { sleep 2; createdb -p "$port" mdlp 2>/dev/null || true; }
  # pgvector is a Postgres EXTENSION, not a service: enable it in the truth DB and ONLY scale
  # the vector role if CREATE EXTENSION actually succeeds (version-specific — see role_hint).
  if [ "$role" = "vector" ]; then
    if ! psql "$(role_dsn truth)" -c "CREATE EXTENSION IF NOT EXISTS vector" >/dev/null 2>&1; then
      echo "    ✗ pgvector extension not available for the running Postgres — '$role' stays EMBEDDED."
      echo "      ↳ $(role_hint vector)"
      FAILED+=("$role"); continue
    fi
  fi
  if [ "${MDLP_SKIP_PIP:-0}" = "1" ]; then
    echo "    (MDLP_SKIP_PIP=1 — skipping $role driver install)"
  else
    "$PY" -m pip install -q "$(role_driver "$role")" 2>/dev/null || echo "    (install the $role driver manually if needed)"
  fi
  TOUCHED+=("$role")
  PY_ASSIGN="${PY_ASSIGN}new[\"${role}\"] = \"$(role_dsn "$role")\"
"
  echo "    ✓ $role scaled -> $(role_dsn "$role")"
done

if [ "$DRY" = "1" ]; then
  echo "DRY: would scale (only if the install succeeds):"
  for r in ${TOUCHED[@]+"${TOUCHED[@]}"}; do printf '    %s = "%s"\n' "$r" "$(role_dsn "$r")"; done
  exit 0
fi

# python removal lines for failed roles -> revert them to embedded (clears stale false DSNs)
PY_REMOVE=""
for r in ${FAILED[@]+"${FAILED[@]}"}; do PY_REMOVE="${PY_REMOVE}existing.pop(\"${r}\", None)
"; done

# merge into mdlp.toml: scale succeeded roles, revert failed ones, keep untouched roles --------
"$PY" <<PYEOF
import os
toml_path = "$TOML"
new = {}
${PY_ASSIGN}
existing = {}
if os.path.exists(toml_path):
    in_stores = False
    for line in open(toml_path, encoding="utf-8"):
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            in_stores = (s == "[stores]"); continue
        if in_stores and "=" in s and not s.startswith("#"):
            k, _, v = s.partition("=")
            existing[k.strip()] = v.strip().strip('"')
existing.update(new)
${PY_REMOVE}
with open(toml_path, "w", encoding="utf-8") as fh:
    fh.write("# Written by mdlp/setup-stores.sh — scaled roles on MDLP's custom ports. Omitted roles stay embedded.\n")
    fh.write("[stores]\n")
    for k in sorted(existing):
        fh.write(f'{k} = "{existing[k]}"\n')
print("==> wrote", toml_path)
PYEOF

echo "MDLP now uses the scaled role(s). Status:  $PY -m mdlp.cli stores --status"

# install-time LEARN: now that a store is scaled, ingest any existing project outcomes so
# per-agent competence (and dispatch routing) starts populated from the old session data.
SROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ ${#TOUCHED[@]} -gt 0 ] && [ -f "$SROOT/scripts/mdlp-learn.sh" ]; then
  rm -f "${HOME_DIR}/.mdlp-ingest-watermark"          # force a fresh ingest of existing data
  echo "==> ingesting existing project outcomes into MDLP (install-time learn)"
  bash "$SROOT/scripts/mdlp-learn.sh" "$SROOT" || true
fi
