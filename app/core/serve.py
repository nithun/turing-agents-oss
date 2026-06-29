#!/usr/bin/env python3
"""turing serve — a local browser UI over the same core (pure stdlib, no deps).

Serves the SAME dashboard asset the MCP App uses (app/core/dashboard.html), so the
full dashboard UI works in a plain browser, independent of whether the host
renders MCP-App UI. The page auto-detects http(s) and switches to fetch/SSE/POST.

  GET  /                       the dashboard SPA (render_app)
  GET  /api/model              the fleet model as JSON
  GET  /api/events             Server-Sent Events — pushes the model when files change
  POST /api/task/move          {project, task, status}   drive the board lifecycle
  POST /api/task/assign        {project, task, assignee}  from the browser
  POST /api/task/add           {project, title, assignee, priority, labels, due}
  POST /api/task/set           {project, task, priority, labels, due}  issue richness
  POST /api/task/comment       {project, task, body, author}  append to the issue thread
  POST /api/task/harvest       {project, task}  harvest a Done task into a starter SKILL.md
  GET  /api/team               ?project=[&agent=]  per-teammate rollup from audit.jsonl (or one agent)
  GET  /api/chat               ?project=&agent=  the private 1:1 chat thread with an agent
  POST /api/chat               {project, agent, body}  append a message to that sandboxed thread
  POST /api/chat/reply         {project, agent}  spawn the agent HEADLESS to reply in the thread
  GET  /api/inbox              ?project=&unread=1  the notification hub for @you (newest first)
  POST /api/inbox/read         {project, ids?:[...]}  mark notifications read (omit ids / "all" → all)
  POST /api/project/dispatch   {project}  spawn the project's dispatcher HEADLESS to work the board
  POST /api/project/github-sync {project}  link GitHub PRs to tasks via the `gh` CLI; auto-Done on merge
  POST /api/autopilot/run      {project, name}  fire one autopilot now (manual "Run now")
  GET  /api/autopilot/runs     ?project=&name=  the autopilot run history (optionally one)
  GET  /api/mdlp/stores        per-role MDLP store status (installed/running/backend)
  GET  /api/mdlp/stores/log    tail of the background provisioning log
  POST /api/mdlp/stores/provision   {roles:[...] | ["all"]}  brew-install missing stores
  POST /api/mdlp/stores/configure   {role, dsn}             point a role at an existing instance

Bound to 127.0.0.1 — single-user, local-first; no auth boundary on localhost.

The /api/mdlp/* routes shell out to mdlp/ (CLI + setup-stores.sh) and do plain file IO on
~/.turing-agents/mdlp.toml — app/ NEVER imports mdlp (the one-directional, file-native
bridge). With no mdlp/ present they degrade to {available:false}, so app/ still runs alone.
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
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import turing_core as core  # app/core is on sys.path (CLI inserts it; pytest pythonpath)

# --- MDLP store provisioning bridge (shell-out only; app/ never imports mdlp) ----------
_MDLP_ROLES = {"truth", "state", "vector", "graph", "cache"}


def _repo_root() -> Path:
    """Repo root where mdlp/ and app/ live — from source OR a packaged .app (RESOURCEPATH)."""
    rp = os.environ.get("RESOURCEPATH")
    if rp and (Path(rp) / "mdlp").exists():
        return Path(rp)
    return Path(__file__).resolve().parents[2]   # app/core/serve.py -> repo root


def _turing_home() -> Path:
    return Path(os.environ.get("TURING_HOME") or os.path.expanduser("~/.turing-agents"))


def _mdlp_available() -> bool:
    return (_repo_root() / "mdlp" / "setup-stores.sh").exists()


# The full 5-store hybrid. Status detection is pure stdlib (socket probe + the brew binary +
# reading ~/.turing-agents/mdlp.toml) so it works identically in source AND the packaged .app —
# the .app cannot run `python -m mdlp.cli` (its sys.executable is the app launcher, and mdlp
# isn't bundle-importable), so we DO NOT shell out to mdlp here. app/ still never imports mdlp.
_MDLP_SPECS = [
    ("truth", "PostgreSQL", "postgresql@17", 5432, "postgresql://localhost/mdlp", "canonical ledger (source of truth)"),
    ("state", "MongoDB", "mongodb-community", 27017, "mongodb://localhost:27017/mdlp", "inferred competence states P(S)"),
    ("vector", "Postgres (pgvector)", "pgvector", 5432, "pgvector://localhost/mdlp", "semantic recall / clustering"),
    ("graph", "Neo4j", "neo4j", 7687, "neo4j://neo4j@localhost:7687", "competence-pathway graph"),
    ("cache", "Redis", "redis", 6379, "redis://localhost:6379/0", "hot layer / cache"),
]
# label / probe-port / formula follow the RESOLVED backend (DSN scheme), not the role default —
# so a vector role pointed at pgvector reports Postgres + probes the Postgres port (not Qdrant:6333).
_BACKEND_LABEL = {"postgresql": "PostgreSQL", "postgres": "PostgreSQL", "mongo": "MongoDB",
                  "qdrant": "Qdrant", "pgvector": "Postgres (pgvector)", "neo4j": "Neo4j", "redis": "Redis"}
_BACKEND_PORT = {"postgresql": 5432, "postgres": 5432, "pgvector": 5432, "mongo": 27017,
                 "qdrant": 6333, "neo4j": 7687, "redis": 6379}
_BACKEND_FORMULA = {"postgresql": "postgresql", "postgres": "postgresql", "pgvector": "pgvector",
                    "mongo": "mongodb-community", "qdrant": "qdrant", "neo4j": "neo4j", "redis": "redis"}


def _dsn_port(dsn: str, default: int) -> int:
    """Pull ``:PORT`` from a DSN's ``scheme://[user@]host:port`` authority, else ``default``."""
    import re
    m = re.search(r"://[^/@]*@?[^/:]*:(\d+)", dsn or "")
    return int(m.group(1)) if m else default


def _port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.4):
            return True
    except OSError:
        return False


def _brew_formulae() -> set:
    if not shutil.which("brew"):
        return set()
    try:
        out = subprocess.run(["brew", "list", "--formula"], capture_output=True, text=True, timeout=8)
        return {x.strip() for x in out.stdout.split() if x.strip()}
    except (OSError, subprocess.SubprocessError):
        return set()


def _scaled_roles() -> dict:
    """role -> dsn from ~/.turing-agents/mdlp.toml [stores] (an explicit DSN scales a role off
    the embedded floor). Tolerant of a missing/old toml."""
    toml = _turing_home() / "mdlp.toml"
    out: dict = {}
    if not toml.exists():
        return out
    in_stores = False
    try:
        for line in toml.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s.startswith("[") and s.endswith("]"):
                in_stores = (s == "[stores]"); continue
            if in_stores and "=" in s and not s.startswith("#"):
                k, _, v = s.partition("="); out[k.strip()] = v.strip().strip('"')
    except OSError:
        pass
    return out


def mdlp_store_status() -> dict:
    """Per-role MDLP store status — pure stdlib (port probe + brew + mdlp.toml), no mdlp
    dependency, so it works in the packaged .app. The embedded tier is always the floor, so
    available is always true."""
    scaled = _scaled_roles()
    formulae = _brew_formulae()
    home = _turing_home()
    roles = []
    for role, label, formula, port, default_dsn, purpose in _MDLP_SPECS:
        dsn = scaled.get(role, "")
        is_scaled = bool(dsn)
        backend = dsn.split("://", 1)[0] if "://" in dsn else ("embedded" if not is_scaled else dsn)
        # resolve display/probe to the configured backend (e.g. vector -> pgvector on the PG port)
        eff_label = _BACKEND_LABEL.get(backend, label) if is_scaled else label
        eff_formula = _BACKEND_FORMULA.get(backend, formula)
        eff_port = _dsn_port(dsn, _BACKEND_PORT.get(backend, port)) if is_scaled else port
        base = eff_formula.split("@", 1)[0]   # match version-stripped on both sides (brew: "postgresql@17")
        roles.append({
            "role": role, "label": eff_label, "purpose": purpose, "formula": eff_formula, "port": eff_port,
            "backend": backend, "scaled": is_scaled, "configured": is_scaled,
            "dsn": dsn or (default_dsn if is_scaled else ""), "default_dsn": default_dsn,
            "installed": any(f == eff_formula or f.split("@", 1)[0] == base for f in formulae),
            "running": _port_open(eff_port) if is_scaled else False,
        })
    return {"available": True, "brew": bool(shutil.which("brew")),
            "home": str(home), "toml": str(home / "mdlp.toml"), "roles": roles}


def mdlp_provision(roles) -> dict:
    """Kick off brew install of the given store roles in the background (fire-and-forget,
    output → ~/.turing-agents/provision.log). Idempotent: setup-stores.sh skips what's there."""
    if not _mdlp_available():
        return {"started": False, "error": "mdlp not available"}
    roles = [r for r in (roles or []) if r in _MDLP_ROLES]
    args = ["all"] if not roles else roles
    home = _turing_home(); home.mkdir(parents=True, exist_ok=True)
    log = home / "provision.log"
    script = str(_repo_root() / "mdlp" / "setup-stores.sh")
    try:
        lf = open(log, "ab")
        lf.write(f"\n=== provision {args} ===\n".encode())
        lf.flush()
        subprocess.Popen(["bash", script, *args], cwd=str(_repo_root()),
                         stdout=lf, stderr=subprocess.STDOUT)
    except OSError as ex:
        return {"started": False, "error": str(ex)}
    return {"started": True, "roles": args, "log": str(log)}


def mdlp_provision_log(limit: int = 8000) -> str:
    try:
        return (_turing_home() / "provision.log").read_bytes()[-limit:].decode(errors="replace")
    except OSError:
        return ""


def mdlp_configure(role: str, dsn: str) -> dict:
    """Point a role at an EXISTING instance by writing its DSN into ~/.turing-agents/mdlp.toml
    (merge-preserving other roles). Empty dsn reverts the role to embedded. Pure file IO."""
    if role not in _MDLP_ROLES:
        raise ValueError(f"unknown role: {role}")
    home = _turing_home(); home.mkdir(parents=True, exist_ok=True)
    toml = home / "mdlp.toml"
    existing: dict[str, str] = {}
    if toml.exists():
        in_stores = False
        for line in toml.read_text().splitlines():
            s = line.strip()
            if s.startswith("[") and s.endswith("]"):
                in_stores = (s == "[stores]"); continue
            if in_stores and "=" in s and not s.startswith("#"):
                k, _, v = s.partition("="); existing[k.strip()] = v.strip().strip('"')
    if dsn:
        existing[role] = dsn
    else:
        existing.pop(role, None)
    lines = ["# Written by the Turing Agents desktop app — MDLP store roles. "
             "Omitted roles stay embedded.", "[stores]"]
    lines += [f'{k} = "{existing[k]}"' for k in sorted(existing)]
    toml.write_text("\n".join(lines) + "\n")
    return {"ok": True, "role": role, "dsn": dsn, "toml": str(toml)}


# --- First-run setup wizard (state + daemon token) -------------------------------------
def _setup_marker() -> Path:
    return _turing_home() / ".setup-complete"


def setup_state() -> dict:
    """What the wizard needs to decide whether to show: is setup done, and how many projects
    are registered. The desktop app opens the wizard on first launch when complete is false."""
    return {"complete": _setup_marker().exists(), "projects": len(core.load_registry())}


def setup_complete() -> dict:
    home = _turing_home(); home.mkdir(parents=True, exist_ok=True)
    _setup_marker().write_text("")
    return {"ok": True}


def daemon_configure(token: str) -> dict:
    """Write the headless OAuth token to ~/.turing-agents/daemon.env (chmod 600) so the
    background curator can authenticate (launchd can't read the Keychain). Merge-preserving:
    keeps any other lines (e.g. an ANTHROPIC_API_KEY), replaces only the token line."""
    token = (token or "").strip()
    if not token:
        raise ValueError("empty token")
    home = _turing_home(); home.mkdir(parents=True, exist_ok=True)
    envf = home / "daemon.env"
    kept = []
    if envf.exists():
        kept = [ln for ln in envf.read_text().splitlines()
                if not ln.strip().startswith("export CLAUDE_CODE_OAUTH_TOKEN=")]
    else:
        kept = ["# Turing Agents — daemon credentials (chmod 600; sourced by scripts/evolve.sh)."]
    kept.append(f'export CLAUDE_CODE_OAUTH_TOKEN="{token}"')
    envf.write_text("\n".join(kept) + "\n")
    os.chmod(envf, 0o600)
    return {"ok": True, "env": str(envf)}

# --- First-run preflight (readiness check + guided fixes) ------------------------------
def preflight() -> dict:
    """Is the app ready to do real work, and if not, exactly what to fix. Pure presence checks
    — NEVER makes a paid `claude` call (that's the explicit 'Test connection' action). Levels:
    required (blocks core work) / recommended (autonomy + learning) / optional (zero-infra floor)."""
    checks = []

    claude = shutil.which("claude")
    checks.append({
        "id": "claude_cli", "label": "Claude CLI installed", "level": "required", "ok": bool(claude),
        "detail": f"found at {claude}" if claude else "the `claude` command is not on PATH",
        "fix": None if claude else "Install Claude Code (https://claude.com/claude-code), then reopen the app."})

    envf = _turing_home() / "daemon.env"
    has_token = False
    if envf.exists():
        txt = envf.read_text(errors="ignore")
        has_token = ("CLAUDE_CODE_OAUTH_TOKEN" in txt) or ("ANTHROPIC_API_KEY" in txt)
    checks.append({
        "id": "headless_credential", "label": "Headless credential (autonomy & learning)",
        "level": "recommended", "ok": has_token,
        "detail": "daemon.env has a token" if has_token else
                  "no headless token — background dispatch, the curator, and the learning runner can't authenticate",
        "fix": None if has_token else
               "Run `claude setup-token` in a terminal, then paste the token in Settings (it's saved to ~/.turing-agents/daemon.env, chmod 600)."})

    nproj = len(core.load_registry())
    checks.append({
        "id": "project", "label": "A project registered", "level": "required", "ok": nproj > 0,
        "detail": f"{nproj} project(s) registered" if nproj else "no projects yet",
        "fix": None if nproj else "Add a Claude/Cowork project in the setup wizard."})

    st = mdlp_store_status()
    running = sum(1 for r in st["roles"] if r.get("running"))
    scaled = sum(1 for r in st["roles"] if r.get("scaled"))
    checks.append({
        "id": "stores", "label": "MDLP data stores", "level": "optional", "ok": True,
        "detail": (f"embedded (zero-infra) tier — nothing to install" if not scaled else
                   f"{running}/{len(st['roles'])} scaled stores running (embedded floor always works)"),
        "fix": None})

    required_ok = all(c["ok"] for c in checks if c["level"] == "required")
    return {"ready": required_ok,
            "summary": "Ready to work" if required_ok else "Setup needed before the app can do real work",
            "checks": checks}


def preflight_test_claude() -> dict:
    """The ONLY preflight action that spends a call: run one tiny `claude -p` to verify the
    credential actually authenticates (sourcing the daemon.env token the app's headless features
    use). Explicit on purpose — never run on launch. Reports cost so the spend is visible."""
    if not shutil.which("claude"):
        return {"ok": False, "error": "claude CLI not installed",
                "hint": "Install Claude Code (https://claude.com/claude-code)."}
    env = dict(os.environ)
    envf = _turing_home() / "daemon.env"
    if envf.exists():
        for ln in envf.read_text(errors="ignore").splitlines():
            ln = ln.strip()
            if ln.startswith("export ") and "=" in ln:
                k, _, v = ln[len("export "):].partition("=")
                env[k.strip()] = v.strip().strip('"')
    try:
        proc = subprocess.run(["claude", "-p", "Reply with only the word OK.", "--output-format", "json"],
                              capture_output=True, text=True, timeout=60, env=env)
        data = json.loads(proc.stdout or "{}")
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        return {"ok": False, "error": str(e)[:140]}
    if data.get("is_error"):
        return {"ok": False, "error": (data.get("result") or "authentication error")[:140],
                "hint": "Run `claude setup-token` and save the token in Settings."}
    return {"ok": True, "result": (data.get("result") or "").strip()[:40],
            "cost_usd": data.get("total_cost_usd")}


# files whose mtime signals "the fleet changed" → SSE pushes a fresh model
_WATCH = ["tasks/BOARD.md", "tasks/comments.jsonl", ".claude/memory/audit.jsonl",
          ".claude/memory/evolution-log.jsonl", ".claude/memory/interactions.jsonl",
          ".claude/memory/autopilot-runs.jsonl", ".claude/memory/inbox.jsonl",
          ".claude/memory/inbox-read.json"]


def _fingerprint() -> float:
    newest = 0.0
    for e in core.load_registry():
        root = Path(e["path"])
        for rel in _WATCH:
            try:
                newest = max(newest, (root / rel).stat().st_mtime)
            except OSError:
                pass
    return newest


class Handler(BaseHTTPRequestHandler):
    server_version = "turing-serve"

    def log_message(self, *a):  # keep the console quiet
        pass

    def _send(self, code: int, body, ctype: str = "application/json") -> None:
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    # --- GET ---------------------------------------------------------------
    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            return self._send(200, core.render_app(), "text/html; charset=utf-8")
        if path == "/api/model":
            return self._send(200, json.dumps(core.app_model()))
        if path == "/api/events":
            return self._sse()
        if path == "/api/mdlp/stores":
            return self._send(200, json.dumps(mdlp_store_status()))
        if path == "/api/mdlp/stores/log":
            return self._send(200, json.dumps({"log": mdlp_provision_log()}))
        if path == "/api/claude/projects":
            return self._send(200, json.dumps({"projects": core.discover_claude_projects()}))
        if path == "/api/setup/state":
            return self._send(200, json.dumps(setup_state()))
        if path == "/api/preflight":
            return self._send(200, json.dumps(preflight()))
        if path == "/api/skill":
            from urllib.parse import parse_qs, urlsplit
            q = parse_qs(urlsplit(self.path).query)
            e = core.find((q.get("project") or [""])[0])
            if not e:
                return self._send(404, json.dumps({"error": "project not found"}))
            try:
                return self._send(200, json.dumps(core.skill_content(e, (q.get("name") or [""])[0])))
            except (ValueError, OSError) as ex:
                return self._send(400, json.dumps({"error": str(ex)}))
        if path == "/api/team":
            from urllib.parse import parse_qs, urlsplit
            q = parse_qs(urlsplit(self.path).query)
            e = core.find((q.get("project") or [""])[0])
            if not e:
                return self._send(404, json.dumps({"error": "project not found"}))
            agent = (q.get("agent") or [""])[0]
            try:
                rollup = core.agent_profile(e, agent) if agent else core.team(e)
            except (ValueError, OSError) as ex:
                return self._send(400, json.dumps({"error": str(ex)}))
            return self._send(200, json.dumps({"team": rollup}))
        if path == "/api/chat":
            from urllib.parse import parse_qs, urlsplit
            q = parse_qs(urlsplit(self.path).query)
            e = core.find((q.get("project") or [""])[0])
            if not e:
                return self._send(404, json.dumps({"error": "project not found"}))
            agent = (q.get("agent") or [""])[0]
            try:
                msgs = core.chat_history(e, agent)
            except (ValueError, OSError) as ex:
                return self._send(400, json.dumps({"error": str(ex)}))
            return self._send(200, json.dumps({"agent": agent, "messages": msgs}))
        if path == "/api/autopilot/runs":
            from urllib.parse import parse_qs, urlsplit
            q = parse_qs(urlsplit(self.path).query)
            e = core.find((q.get("project") or [""])[0])
            if not e:
                return self._send(404, json.dumps({"error": "project not found"}))
            name = (q.get("name") or [None])[0]
            return self._send(200, json.dumps({"runs": core.autopilot_runs(e, name)}))
        if path == "/api/inbox":
            from urllib.parse import parse_qs, urlsplit
            q = parse_qs(urlsplit(self.path).query)
            e = core.find((q.get("project") or [""])[0])
            if not e:
                return self._send(404, json.dumps({"error": "project not found"}))
            unread = (q.get("unread") or ["0"])[0] in ("1", "true")
            return self._send(200, json.dumps({"items": core.inbox(e, unread_only=unread)}))
        return self._send(404, json.dumps({"error": "not found"}))

    def _sse(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "keep-alive")
        self.end_headers()

        def push():
            self.wfile.write(b"event: model\ndata: "
                             + json.dumps(core.app_model()).encode() + b"\n\n")
            self.wfile.flush()
        try:
            push()
            last, idle = _fingerprint(), 0
            while True:
                time.sleep(1.0)
                fp = _fingerprint()
                if fp != last:
                    last, idle = fp, 0
                    push()
                else:
                    idle += 1
                    if idle >= 15:  # heartbeat so proxies/clients keep the stream open
                        self.wfile.write(b": ping\n\n")
                        self.wfile.flush()
                        idle = 0
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    # --- POST (board actions from the browser) -----------------------------
    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        n = int(self.headers.get("Content-Length", 0) or 0)
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self._send(400, json.dumps({"error": "bad json"}))

        # first-run setup wizard
        if path == "/api/setup/complete":
            return self._send(200, json.dumps(setup_complete()))
        if path == "/api/daemon/configure":
            try:
                return self._send(200, json.dumps(daemon_configure(body.get("token", ""))))
            except ValueError as ex:
                return self._send(400, json.dumps({"error": str(ex)}))
        if path == "/api/preflight/test-claude":
            return self._send(200, json.dumps(preflight_test_claude()))

        # MDLP store provisioning (no project required) — drive the desktop Stores view
        if path == "/api/mdlp/stores/provision":
            return self._send(200, json.dumps(mdlp_provision(body.get("roles"))))
        if path == "/api/mdlp/stores/configure":
            try:
                return self._send(200, json.dumps(mdlp_configure(body["role"], body.get("dsn", ""))))
            except (KeyError, ValueError) as ex:
                return self._send(400, json.dumps({"error": str(ex)}))

        # project management (no existing project required) — add a project from the UI
        if path in ("/api/project/register", "/api/project/scaffold"):
            target = body.get("path", "")
            try:
                if path == "/api/project/scaffold":
                    core.scaffold(target)          # graft the framework into a plain folder
                r = core.register(target)
                return self._send(200, json.dumps({"ok": True, "name": r["name"], "path": r["path"]}))
            except (ValueError, OSError) as ex:
                return self._send(400, json.dumps({"error": str(ex)}))

        # board actions (require an existing project)
        e = core.find(body.get("project", ""))
        if not e:
            return self._send(404, json.dumps({"error": "project not found"}))
        try:
            if path == "/api/task/move":
                r = core.task_move(e, body["task"], body["status"])
            elif path == "/api/task/assign":
                r = core.task_assign(e, body["task"], body["assignee"])
            elif path == "/api/task/add":
                r = core.task_add(e, body["title"], body.get("assignee", "@you"),
                                  body.get("priority", "Medium"), body.get("labels"),
                                  body.get("due", ""))
            elif path == "/api/task/set":
                r = core.task_set(e, body["task"], body.get("priority"), body.get("labels"),
                                  body.get("due"))
            elif path == "/api/task/comment":
                r = core.task_comment(e, body["task"], body.get("body", ""),
                                      body.get("author", "@you"))
            elif path == "/api/task/harvest":
                r = core.harvest_skill(e, body["task"])
            elif path == "/api/task/describe":
                r = core.task_set_description(e, body["task"], body.get("description", ""))
            # agent chat — a private, SANDBOXED 1:1 thread (never touches the board)
            elif path == "/api/chat":
                r = core.chat_send(e, body["agent"], body.get("body", ""))
            elif path == "/api/chat/reply":
                r = core.chat_reply(e, body["agent"])
            # project lifecycle — drive the fleet from the app (wraps the core verbs)
            elif path == "/api/project/evolve":
                core.evolve(e); r = {"evolving": True}
            elif path == "/api/project/pause":
                core.pause(e); r = {"daemon": "paused"}
            elif path == "/api/project/resume":
                core.resume(e); r = {"daemon": "resumed"}
            elif path == "/api/project/daemon":
                core.enable_daemon(e); r = {"daemon": "enabling"}
            elif path == "/api/project/dispatch":
                r = core.dispatch_project(e)
            elif path == "/api/project/github-sync":
                # gh-missing → FileNotFoundError (OSError); gh non-zero exit / unparseable
                # output → RuntimeError; gh hang → subprocess.TimeoutExpired. All caught below.
                r = core.github_sync(e)
            elif path == "/api/inbox/read":
                ids = body.get("ids")
                r = core.inbox_mark_read(e, ids if ids not in (None, "all") else None)
            elif path == "/api/autopilot/run":
                r = core.autopilot_run(e, body["name"], source="manual")
            elif path == "/api/project/unregister":
                core.unregister(e["path"]); r = {"removed": e["name"]}
            else:
                return self._send(404, json.dumps({"error": "not found"}))
            return self._send(200, json.dumps({"ok": True, "result": r}))
        except (KeyError, ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as ex:
            return self._send(400, json.dumps({"error": str(ex)}))


def make_server(port: int = 8765) -> ThreadingHTTPServer:
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    httpd.daemon_threads = True  # SSE threads never block shutdown
    return httpd


def serve(port: int = 8765, open_browser: bool = False) -> None:
    httpd = make_server(port)
    url = f"http://127.0.0.1:{port}/"
    print(f"turing serve → {url}  (Ctrl-C to stop)")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped.")
    finally:
        httpd.server_close()
