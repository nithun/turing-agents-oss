"""Turing Agents — local control-plane CORE engine.

The reusable brain shared by every surface (CLI, MCP server, and a future desktop
app). It manages a local project registry and reads each project's file-native
state directly — no database, no server, no Docker. Projects stay fully isolated:
this only ever READS their files and triggers their own scripts.

Pure standard library (Python 3.9+). A desktop app later calls these same
functions (or a thin `turing serve` JSON wrapper over them) — no rewrite.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

HOME = Path.home()
CONFIG_DIR = Path(os.environ.get("TURING_HOME", HOME / ".turing-agents"))
REGISTRY = CONFIG_DIR / "registry.json"
DASHBOARD = CONFIG_DIR / "dashboard.html"
STATE = CONFIG_DIR / "state.json"
FLEET_LOG = CONFIG_DIR / "FLEET-LOG.md"
FLEET_DISABLED = CONFIG_DIR / "DISABLED"


# --- registry ---------------------------------------------------------------

def _ensure_config() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def load_registry() -> list[dict]:
    if REGISTRY.exists():
        try:
            return json.loads(REGISTRY.read_text()).get("projects", [])
        except (ValueError, OSError):
            return []
    return []


def save_registry(projects: list[dict]) -> None:
    _ensure_config()
    REGISTRY.write_text(json.dumps({"projects": projects}, indent=2))


def is_turing_repo(path: os.PathLike | str) -> bool:
    """A directory is a Turing Agents project if it has CLAUDE.md + .claude/agents."""
    p = Path(path)
    return (p / "CLAUDE.md").exists() and (p / ".claude" / "agents").is_dir()


def register(path: str) -> dict:
    p = Path(path).expanduser().resolve()
    if not is_turing_repo(p):
        raise ValueError(f"Not a Turing Agents project (missing CLAUDE.md or .claude/agents): {p}")
    projects = load_registry()
    if any(x["path"] == str(p) for x in projects):
        return {"name": p.name, "path": str(p), "already": True}
    projects.append({"name": p.name, "path": str(p)})
    save_registry(projects)
    return {"name": p.name, "path": str(p), "already": False}


def _framework_root() -> Path:
    """Where the framework template lives — the repo root from source, or the bundle's
    Resources (py2app sets RESOURCEPATH) inside a packaged .app."""
    rp = os.environ.get("RESOURCEPATH")
    if rp and (Path(rp) / "CLAUDE.md").exists():
        return Path(rp)
    return Path(__file__).resolve().parents[2]


def _app_version() -> str:
    """The control-plane/app version, single-sourced from the repo's VERSION file (also
    bundled into the .app). Surfaced in app_model so the UI never hardcodes it."""
    try:
        return (_framework_root() / "VERSION").read_text().strip() or "0.0.0"
    except OSError:
        return "0.0.0"


def scaffold(dest: str) -> str:
    """Graft the framework into an EXISTING project folder so it can be registered:
    copy the agents + CLAUDE.md + scripts from the framework source and seed CLEAN memory
    stubs (so it learns THIS project from zero). No-op if it's already a project."""
    import shutil
    p = Path(dest).expanduser().resolve()
    if not p.exists():
        raise OSError(f"no such folder: {p}")
    if is_turing_repo(p):
        return str(p)                          # already a Turing Agents project
    src = _framework_root()
    (p / ".claude").mkdir(parents=True, exist_ok=True)
    if (src / ".claude" / "agents").exists():
        shutil.copytree(src / ".claude" / "agents", p / ".claude" / "agents", dirs_exist_ok=True)
    # CLAUDE.md is the project's own orientation — copy the framework's only when the
    # project has none. A project being grafted may already have its own CLAUDE.md (its
    # conventions, non-negotiables); clobbering it would erase that. Same rule as the
    # settings.json copy below — never overwrite a file the project already owns.
    if (src / "CLAUDE.md").exists() and not (p / "CLAUDE.md").exists():
        shutil.copy2(src / "CLAUDE.md", p / "CLAUDE.md")
    _graft_framework_scripts(p)                  # fill framework scripts (missing files only)
    # the hooks — the ACTIVE Claude↔Turing integration glue (SessionStart banner + Stop
    # triage). Copy the framework's settings.json only if the project has none (never clobber
    # a user's existing hooks). Without this a scaffolded project is only half-integrated.
    settings_dst = p / ".claude" / "settings.json"
    if (src / ".claude" / "settings.json").exists() and not settings_dst.exists():
        shutil.copy2(src / ".claude" / "settings.json", settings_dst)
    mem = p / ".claude" / "memory"
    mem.mkdir(parents=True, exist_ok=True)
    for jl in ("interactions.jsonl", "audit.jsonl", "evolution-log.jsonl"):
        (mem / jl).touch()
    prof = mem / "project-profile.md"
    if not prof.exists():
        prof.write_text("# Project profile\n\nStatus: UNPROFILED\n")
    # clean board + safety breaker + skills dir so the team board, self-edit gating, and
    # skill-harvesting work from day one (clean stubs — never this repo's own state).
    (p / "skills").mkdir(exist_ok=True)
    cb = mem / "circuit-breaker.json"
    if not cb.exists():
        cb.write_text('{"mode":"aggressive","skills":{"status":"open","recent_outcomes":[]},'
                      '"agents":{"status":"open","recent_outcomes":[]},'
                      '"memory":{"status":"open","recent_outcomes":[]},"last_run":null}\n')
    board = p / "tasks" / "BOARD.md"
    if not board.exists():
        board.parent.mkdir(parents=True, exist_ok=True)
        board.write_text("# Task board\n\nLifecycle: Backlog → Assigned → In Progress → "
                         "Blocked → Review → Done.\n\n## Backlog\n| ID | Title | Assignee | "
                         "Notes |\n|---|---|---|---|\n| _none yet_ | | | |\n\n## Done\n| ID | "
                         "Title | Assignee | Closed | Skill harvested? |\n|---|---|---|---|---|\n",
                         encoding="utf-8")
    return str(p)


def _resolve_project_cwd(d: Path) -> str | None:
    """The real filesystem path for a `~/.claude/projects/<encoded>` dir. Reads the `cwd`
    recorded in a transcript line (reliable); the encoded dir name is lossy, so we don't
    guess from it."""
    try:
        transcripts = sorted(d.glob("*.jsonl"))
    except OSError:
        return None
    for jf in transcripts[:3]:
        try:
            with jf.open(encoding="utf-8", errors="replace") as fh:
                for i, line in enumerate(fh):
                    if i > 40:
                        break
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        cwd = json.loads(line).get("cwd")
                    except ValueError:
                        continue
                    if cwd:
                        return str(Path(cwd))
        except OSError:
            continue
    return None


def discover_claude_projects() -> list[dict]:
    """Every project you've opened in Claude Code / Cowork (from `~/.claude/projects/`),
    flagged for whether it's already Turing-enabled and already registered. Powers the setup
    wizard's 'include my existing Cowork projects' step — read-only, no mutation."""
    base = Path.home() / ".claude" / "projects"
    if not base.is_dir():
        return []
    registered = {x.get("path") for x in load_registry()}
    seen: set[str] = set()
    out: list[dict] = []
    for d in sorted(base.iterdir()):
        if not d.is_dir():
            continue
        real = _resolve_project_cwd(d)
        if not real or real in seen:
            continue
        seen.add(real)
        rp = Path(real)
        out.append({
            "path": real,
            "name": rp.name,
            "exists": rp.exists(),
            "turing": is_turing_repo(rp) if rp.exists() else False,
            "registered": real in registered,
        })
    return out


def unregister(name_or_path: str) -> bool:
    resolved = str(Path(name_or_path).expanduser().resolve()) if os.sep in name_or_path else None
    projects = load_registry()
    kept = [x for x in projects if x["name"] != name_or_path and x["path"] != (resolved or name_or_path)]
    if len(kept) == len(projects):
        return False
    save_registry(kept)
    return True


def find(name_or_path: str) -> dict | None:
    resolved = str(Path(name_or_path).expanduser().resolve()) if os.sep in name_or_path else None
    for x in load_registry():
        if x["name"] == name_or_path or x["path"] == (resolved or name_or_path):
            return x
    return None


# --- reading project state (the repo is always the source of truth) ----------

def _read(root: Path, rel: str) -> str:
    fp = root / rel
    try:
        return fp.read_text(encoding="utf-8", errors="replace") if fp.exists() else ""
    except OSError:
        return ""


def _count_open_tasks(board: str) -> int:
    open_count, in_done = 0, False
    for line in board.splitlines():
        if line.startswith("## Done") or line.startswith("## Dropped"):
            in_done = True
        elif line.startswith("## "):
            in_done = False
        if not in_done and line.strip().startswith("| T-"):
            open_count += 1
    return open_count


def _latest_evolution(log: str) -> str:
    out, started = [], False
    for line in log.splitlines():
        if line.startswith("## "):
            if started:
                break
            started = True
        if started:
            out.append(line)
    return "\n".join(out).strip()


def _daemon_state(root: Path, slug: str) -> str:
    if (root / ".claude" / "daemon" / "DISABLED").exists():
        return "paused"
    # best-effort: is the always-on launchd daemon loaded?
    try:
        out = subprocess.run(
            ["launchctl", "list"], capture_output=True, text=True, timeout=3
        ).stdout
        if f"com.turing-agents.curator.{slug}" in out:
            return "always-on"
    except (OSError, subprocess.SubprocessError):
        pass
    return "in-session"


def _slug(name: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-")


def project_status(entry: dict) -> dict:
    root = Path(entry["path"])
    if not root.exists():
        return {"name": entry["name"], "path": entry["path"], "exists": False}
    profile = _read(root, ".claude/memory/project-profile.md")
    board = _read(root, "tasks/BOARD.md")
    lessons = _read(root, ".claude/memory/lessons.md")
    return {
        "name": entry["name"],
        "path": entry["path"],
        "exists": True,
        "profiled": bool(profile) and "UNPROFILED" not in profile,
        "daemon": _daemon_state(root, _slug(entry["name"])),
        "open_tasks": _count_open_tasks(board),
        "lessons": lessons.count("\n- L-"),
        "version": _read(root, "VERSION").strip() or "—",
        "last_evolution": _latest_evolution(_read(root, "EVOLUTION-LOG.md")),
    }


def all_status() -> list[dict]:
    return [project_status(e) for e in load_registry()]


# --- actions (trigger the project's OWN scripts; never edit its files) -------

def evolve(entry: dict) -> bool:
    root = Path(entry["path"])
    script = root / "scripts" / "evolve.sh"
    if not script.exists():
        raise FileNotFoundError(f"no scripts/evolve.sh in {root}")
    subprocess.Popen(
        ["bash", str(script)], cwd=str(root),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return True


def pause(entry: dict) -> None:
    d = Path(entry["path"]) / ".claude" / "daemon"
    d.mkdir(parents=True, exist_ok=True)
    (d / "DISABLED").touch()


def resume(entry: dict) -> None:
    f = Path(entry["path"]) / ".claude" / "daemon" / "DISABLED"
    if f.exists():
        f.unlink()


def _graft_framework_scripts(root: Path) -> None:
    """Copy the framework's scripts/ into a project, filling ONLY missing files (never
    clobbers the project's own scripts). Lets scaffold complete a fresh graft AND lets
    enable_daemon heal an older project that has agents+CLAUDE.md but no daemon machinery
    (e.g. a real project with its own scripts/ dir that predates the framework scripts)."""
    import shutil
    src = _framework_root() / "scripts"
    if not src.exists():
        return
    for f in src.rglob("*"):
        if not f.is_file():
            continue
        dest = root / "scripts" / f.relative_to(src)
        if dest.exists():
            continue                              # preserve the project's own scripts
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dest)
        if dest.suffix == ".sh":
            try:
                dest.chmod(0o755)
            except OSError:
                pass


def enable_daemon(entry: dict) -> bool:
    """Load the project's always-on launchd curator daemon (runs its scripts/install.sh
    --daemon). Idempotent. Heals older projects (agents+CLAUDE.md but no daemon scripts) by
    grafting the framework's scripts/ — missing files only — before running. The headless
    token in ~/.turing-agents/daemon.env is what lets the loaded daemon authenticate."""
    root = Path(entry["path"])
    _graft_framework_scripts(root)               # heal: ensure the daemon machinery exists
    script = root / "scripts" / "install.sh"
    if not script.exists():
        raise FileNotFoundError(f"no scripts/install.sh in {root} (and none in the framework template)")
    subprocess.Popen(
        ["bash", str(script), "--daemon"], cwd=str(root),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return True


def dispatch_project(entry: dict) -> dict:
    """Spawn the project's `dispatcher` squad-leader HEADLESS via the claude CLI so the
    fleet's agents actually DO the work — not just sit on the board. Mirrors the
    enable_daemon()/evolve.sh spawn style: fire-and-forget Popen, output discarded.

    The prompt tells the dispatcher to read tasks/BOARD.md, route every UNASSIGNED Backlog
    task to the right specialist per .claude/squads.md, spawn it, and update the board.
    Runs in acceptEdits mode; if the project has the daemon's scoped permission settings
    (.claude/daemon/daemon-settings.json) we pass them through (the same sandbox the curator
    daemon uses).

    NOTE: a *real* headless run needs the daemon OAuth token in ~/.turing-agents/daemon.env
    (launchd/headless can't read the Keychain) — this is integration-tested, not exercised in
    unit tests, which mock the spawn. We only require the `claude` binary to be on PATH here.
    """
    if shutil.which("claude") is None:
        _notify(entry, "failed", "attention",
                f"Dispatch failed for {entry['name']}: claude CLI not found", ref=None)
        raise FileNotFoundError("claude CLI not found — needed for headless dispatch")
    root = Path(entry["path"])
    # Hard pause gate: the kill-switch is authoritative — never spawn a headless run for a
    # paused project (or a paused fleet). Don't rely on the spawned agent to self-terminate.
    if (root / ".claude" / "daemon" / "DISABLED").exists() or FLEET_DISABLED.exists():
        return {"dispatched": False, "project": entry["name"], "reason": "paused"}
    prompt = (
        "You are the project DISPATCHER (squad leader) running as a headless background process. "
        "First read .claude/agents/dispatcher.md, .claude/squads.md, and CLAUDE.md, then act exactly "
        "per those rules. Read tasks/BOARD.md and, for EACH unassigned Backlog task (assignee @you, —, "
        "or empty), classify it and route it to the right specialist teammate per .claude/squads.md, "
        "spawn that specialist to do the work, and update the board through the lifecycle "
        "(Assigned → In Progress → Review/Done | Blocked). Log every transition to "
        ".claude/memory/audit.jsonl. Respect every INVARIANTS fence and never invent scope. "
        "If .claude/daemon/DISABLED exists, exit immediately."
    )
    argv = ["claude", "-p", prompt, "--model", "sonnet", "--permission-mode", "acceptEdits"]
    dset = root / ".claude" / "daemon" / "daemon-settings.json"
    if dset.exists():
        argv += ["--settings", str(dset)]
    subprocess.Popen(
        argv, cwd=str(root),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return {"dispatched": True, "project": entry["name"]}


# --- GitHub PR <-> ISSUE linking (Phase 6) via the `gh` CLI -------------------
# Managed-agents tools auto-link PRs to issues and auto-move an issue to Done on PR
# merge; we do the same with the user's existing `gh` auth — no MCP/webhook server. Gated on
# the `gh` binary EXACTLY like dispatch_project gates on `claude`. File-native: links
# persist to tasks/pr-links.jsonl. A PR references a task by mentioning its T-NNN id in
# the PR title, head branch, or body; on a MERGED PR the linked task auto-advances to Done.

_PR_TASK_RE = re.compile(r"\bT-\d+\b")


def _pr_links_path(entry: dict) -> Path:
    return Path(entry["path"]) / "tasks" / "pr-links.jsonl"


def task_prs(entry: dict, task_id: str | None = None) -> list[dict]:
    """Read the PR<->task link store (file-native tasks/pr-links.jsonl), tolerant → []. Each
    record links one task to one PR ({task, pr_number, pr_url, title, state}). Optionally filter
    to one task. Missing file → [] (backward compatible)."""
    out = []
    for line in _read(Path(entry["path"]), "tasks/pr-links.jsonl").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if task_id is None or rec.get("task") == task_id:
            out.append(rec)
    return out


def github_sync(entry: dict) -> dict:
    """Link GitHub PRs to board tasks and auto-close merged ones — file-native.

    Needs the `gh` CLI installed AND authed (`gh auth login`) in the project repo. Gated on the
    `gh` binary EXACTLY like dispatch_project gates on `claude`: a missing binary raises
    FileNotFoundError. Runs `gh pr list --state all --json ...` in the project (cwd=entry path);
    a non-zero exit (not a gh repo / not authed) raises RuntimeError with the stderr tail.

    For each PR we collect referenced task ids (T-NNN in the title, head branch, or body) and
    upsert a link into tasks/pr-links.jsonl, deduped by (pr_number, task). If a PR is MERGED and
    its linked task exists and isn't already Done/Dropped, the task auto-advances to Done.

    Real sync is INTEGRATION-tested against a live repo; unit tests MOCK the `gh` subprocess and
    never call it. Returns {"linked": <count>, "moved_to_done": [task_ids]}."""
    if shutil.which("gh") is None:
        raise FileNotFoundError("gh CLI not found — needed for GitHub sync")
    root = Path(entry["path"])
    proc = subprocess.run(
        ["gh", "pr", "list", "--state", "all", "--json",
         "number,title,url,state,headRefName,body", "--limit", "100"],
        cwd=str(root), capture_output=True, text=True, timeout=20,
    )
    if proc.returncode != 0:
        tail = (proc.stderr or "").strip()[-400:]
        raise RuntimeError(f"gh pr list failed: {tail or 'unknown error'}")
    try:
        prs = json.loads(proc.stdout or "[]")
    except ValueError as ex:
        raise RuntimeError(f"could not parse gh output: {ex}")

    # Build the merged link set: existing links keyed by (pr_number, task), upserted by this run.
    links: dict = {}
    for rec in task_prs(entry):
        key = (rec.get("pr_number"), rec.get("task"))
        links[key] = rec
    tasks = {t["id"]: t for t in task_list(entry)}
    moved: list[str] = []
    # Any PR number returned by this run is rebuilt from scratch: drop its prior links so a
    # PR whose body/title/branch no longer references a task it once matched self-heals
    # (stale links don't linger forever). PR numbers NOT returned this run keep their links.
    seen_numbers = {pr.get("number") for pr in prs if isinstance(pr, dict)}
    links = {k: v for k, v in links.items() if k[0] not in seen_numbers}
    for pr in prs:
        if not isinstance(pr, dict):
            continue
        number = pr.get("number")
        title = pr.get("title") or ""
        url = pr.get("url") or ""
        state = pr.get("state") or ""
        head = pr.get("headRefName") or ""
        body = pr.get("body") or ""
        refs = set(_PR_TASK_RE.findall(title + " " + head + " " + body))
        for task_id in refs:
            # Skip refs to tasks that don't exist on the board (typo'd / stale T-NNN):
            # such links are never surfaced (app_model groups by task id) and would
            # accumulate as invisible dead weight in the store.
            if task_id not in tasks:
                continue
            links[(number, task_id)] = {"task": task_id, "pr_number": number,
                                        "pr_url": url, "title": title, "state": state}
            if state == "MERGED" \
                    and tasks[task_id]["status"] not in ("Done", "Dropped"):
                task_move(entry, task_id, "Done")
                tasks[task_id]["status"] = "Done"     # don't re-move on a duplicate ref
                moved.append(task_id)
    # Rewrite the link store with the merged set (utf-8), one JSON line per link.
    lp = _pr_links_path(entry)
    lp.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(links[k]) for k in sorted(links, key=lambda x: (x[0] or 0, x[1] or ""))]
    lp.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return {"linked": len(links), "moved_to_done": moved}


# --- static HTML dashboard (the zero-infra "desktop" view) -------------------

def render_dashboard(statuses: list[dict]) -> str:
    from html import escape
    rows = []
    for s in statuses:
        if not s.get("exists"):
            rows.append(f"<tr><td>{escape(s['name'])}</td><td colspan=5 class=muted>missing: {escape(s['path'])}</td></tr>")
            continue
        color = {"paused": "#d29922", "always-on": "#3fb950", "in-session": "#58a6ff"}.get(s["daemon"], "#8b949e")
        rows.append(
            f"<tr><td><b>{escape(s['name'])}</b><div class=muted>{escape(s['path'])}</div></td>"
            f"<td style='color:{color}'>{escape(s['daemon'])}</td>"
            f"<td>{'yes' if s['profiled'] else 'no'}</td>"
            f"<td>{s['open_tasks']}</td><td>{s['lessons']}</td><td>{escape(s['version'])}</td></tr>"
        )
    table = "\n".join(rows) or "<tr><td colspan=6 class=muted>No projects registered. Run: turing register &lt;path&gt;</td></tr>"
    return f"""<!doctype html><html><head><meta charset=utf-8><title>Turing Agents</title>
<style>
 body{{margin:0;background:#0b0e14;color:#e6e6e6;font-family:ui-sans-serif,system-ui,sans-serif}}
 .wrap{{max-width:920px;margin:0 auto;padding:2rem}}
 h1{{font-size:20px}} .muted{{opacity:.55;font-size:12px}}
 table{{width:100%;border-collapse:collapse;font-size:14px;margin-top:1rem}}
 th,td{{text-align:left;padding:8px;border-top:1px solid #1d2433}} th{{opacity:.6;font-weight:500}}
</style></head><body><div class=wrap>
<h1>Turing Agents — control plane</h1>
<div class=muted>{len(statuses)} project(s). Generated locally; refresh with <code>turing dashboard</code>.</div>
<table><thead><tr><th>Project</th><th>Daemon</th><th>Profiled</th><th>Open tasks</th><th>Lessons</th><th>Version</th></tr></thead>
<tbody>{table}</tbody></table>
</div></body></html>"""


def write_dashboard(statuses: list[dict] | None = None) -> Path:
    _ensure_config()
    statuses = all_status() if statuses is None else statuses
    DASHBOARD.write_text(render_dashboard(statuses))
    return DASHBOARD


# --- interactive UI (the management dashboard, served as an MCP App) -------
# The control plane's visual surface. ONE self-contained HTML SPA
# (app/core/dashboard.html) renders the whole fleet — board, agents, squads,
# autopilots, runtimes, skills, usage, activity — from a single data projection
# (app_model). Served two ways with no rewrite: as the `ui://` MCP App resource
# (rendered inside Cowork/Code) and by a future `turing serve` in a browser.
# Pure file-native: every field is read from the canonical project files.

APP_RESOURCE_URI = "ui://turing/dashboard.html"
APP_MIME = "text/html;profile=mcp-app"
_DASHBOARD_HTML = Path(__file__).with_name("dashboard.html")


def _read_jsonl(root: Path, rel: str) -> list[dict]:
    raw = _read(root, rel)
    out = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _frontmatter(text: str) -> dict:
    """Parse a leading `---`-fenced YAML-ish header into {key: value} strings.

    Handles `key: value`, `key: [a, b]` (kept as a string), and block scalars
    (`key: >-` / `|` then indented lines). Good enough for agent/skill
    frontmatter — not a full YAML parser.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fm: dict = {}
    key, buf = None, []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = re.match(r"^([A-Za-z_][\w-]*):\s?(.*)$", line)
        if m and not line[:1].isspace():
            if key is not None:
                fm[key] = " ".join(buf).strip()
            key, val = m.group(1), m.group(2).strip()
            if val in (">", ">-", "|", "|-", ""):
                buf = []
            else:
                fm[key] = val
                key, buf = None, []
        elif key is not None:
            buf.append(line.strip())
    if key is not None:
        fm[key] = " ".join(buf).strip()
    return fm


def _first_sentence(text: str, n: int = 120) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    cut = text.split(". ")[0]
    return (cut[: n - 1] + "…") if len(cut) > n else cut


def _read_agents(root: Path) -> list[dict]:
    out = []
    for p in sorted((root / ".claude" / "agents").glob("*.md")):
        fm = _frontmatter(p.read_text(errors="ignore"))
        desc = fm.get("description", "")
        out.append({
            "name": fm.get("name") or p.stem,
            "role": _first_sentence(desc),
            "desc": re.sub(r"\s+", " ", desc)[:260],
            "tools": re.sub(r"[\[\]]", "", fm.get("tools", "")).strip(),
            "model": fm.get("model", ""),
        })
    return out


def _read_skills(root: Path) -> list[dict]:
    out = []
    for sk in sorted((root / "skills").glob("*/SKILL.md")):
        fm = _frontmatter(sk.read_text(errors="ignore"))
        out.append({
            "name": fm.get("name") or sk.parent.name,
            "desc": _first_sentence(fm.get("description", ""), 160),
            "dir": sk.parent.name,
        })
    return out


def skill_content(entry: dict, name: str) -> dict:
    """The full SKILL.md text for a skill, for the detail view. `name` is the skill's dir under
    skills/ — validated to a safe token (no path traversal). {name, content} ('' if missing)."""
    if not name or not re.match(r"^[A-Za-z0-9][\w-]*$", name):
        raise ValueError(f"invalid skill name: {name}")
    p = Path(entry["path"]) / "skills" / name / "SKILL.md"
    try:
        return {"name": name, "content": p.read_text(encoding="utf-8") if p.exists() else ""}
    except OSError:
        return {"name": name, "content": ""}


def _read_autopilots(root: Path) -> list[dict]:
    """Single source of truth for parsing autopilots/<name>.md. Each dict carries the header
    fields (name/enabled/cadence/agent/mode) plus the prompt body and the source file path
    (`_src`, a string). _find_autopilot is a thin lookup over this list — the header parse and
    read-encoding live here only, so the two can never silently diverge."""
    out = []
    d = root / "autopilots"
    if not d.exists():
        return out
    for p in sorted(d.glob("*.md")):
        if p.stem.lower() == "readme":
            continue
        parts = p.read_text(encoding="utf-8", errors="replace").split("\n---", 1)
        head = parts[0]
        body = parts[1].lstrip("\n") if len(parts) > 1 else ""
        ap = {"name": p.stem, "enabled": True, "cadence": "", "agent": "",
              "mode": "", "prompt": body.strip(), "_src": str(p)}
        for line in head.splitlines():
            hm = re.match(r"#\s*Autopilot:\s*(.+)", line)
            if hm:
                ap["name"] = hm.group(1).strip()
                continue
            km = re.match(r"([A-Za-z_]+):\s*(.+)", line)
            if km:
                k, v = km.group(1).lower(), km.group(2).strip()
                if k == "enabled":
                    ap["enabled"] = v.lower() == "true"
                elif k in ("cadence", "agent", "mode"):
                    ap[k] = v
        out.append(ap)
    return out


def _read_squads(root: Path) -> list[dict]:
    text = _read(root, ".claude/squads.md")
    if not text:
        return []
    out = []
    for block in re.split(r"\n(?=#{2,3}\s)", text):
        hm = re.match(r"#{2,3}\s+(.+)", block)
        if not hm or "squad" not in hm.group(1).lower():
            continue
        title = re.sub(r"\s*\(.*?\)\s*", "", hm.group(1)).strip()
        lm = re.search(r"Leader:\s*`([^`]+)`", block)
        leader = lm.group(1) if lm else ""
        members = []
        for nm in re.findall(r"`([a-z][a-z0-9-]+)`", block):
            if nm != leader and nm not in members:
                members.append(nm)
        out.append({"name": title, "leader": leader, "members": members})
    return out


def _read_activity(root: Path, limit: int = 40) -> list[dict]:
    items = []
    for r in _read_jsonl(root, ".claude/memory/audit.jsonl"):
        items.append({"ts": r.get("ts", ""), "type": "transition", "actor": r.get("agent", "—"),
                      "title": f"{r.get('task','')}: {r.get('from','')} → {r.get('to','')}",
                      "kind": r.get("to", "")})
    for r in _read_jsonl(root, ".claude/memory/evolution-log.jsonl"):
        items.append({"ts": r.get("date", ""), "type": "evolution", "actor": r.get("actor", "—"),
                      "title": f"{r.get('action','')}: {r.get('why','')}"[:180],
                      "kind": r.get("outcome", "")})
    for r in _read_jsonl(root, ".claude/memory/interactions.jsonl"):
        items.append({"ts": r.get("date", ""), "type": "interaction", "actor": r.get("actor", "—"),
                      "title": (r.get("intent", "") or "")[:180], "kind": ""})
    items.sort(key=lambda x: x.get("ts", ""), reverse=True)
    return items[:limit]


def _safe(fn, *a, default=None):
    try:
        return fn(*a)
    except Exception:
        return default


def _read_competence(root: Path) -> dict:
    """Per-agent MDLP competence IF the optional Layer-3 wrote a projection
    (`.claude/memory/mdlp-competence.json`). app/ never imports mdlp — it just reads the
    file mdlp produces (the one-directional, file-native bridge). Empty if absent."""
    raw = _read(root, ".claude/memory/mdlp-competence.json")
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except ValueError:
        return {}
    agents = data.get("agents", {}) if isinstance(data, dict) else {}
    return agents if isinstance(agents, dict) else {}


def app_model() -> dict:
    """The whole fleet as plain data — the single projection every view renders from.

    Per project: status + tasks + agents + squads + autopilots + skills + activity.
    Plus flat fleet-level collections (for the cross-project views) and rollup totals.
    A pure read of the canonical files; rebuildable any time.
    """
    projects = []
    total_unread = 0
    flat = {"tasks": [], "agents": [], "squads": [], "autopilots": [], "skills": [], "activity": []}
    for e in load_registry():
        s = project_status(e)
        if s.get("exists"):
            root = Path(e["path"])
            s["unread"] = _safe(_unread_count, e, default=0)   # project-level unread (cheap, O(reads))
            total_unread += s["unread"]
            tasks = _safe(task_list, e, default=[])
            cmts = _safe(task_comments, e, default=[])
            by_task: dict = {}
            for c in cmts:
                by_task.setdefault(c.get("task"), []).append(c)
            prs = _safe(task_prs, e, default=[])         # PR links read ONCE per project
            prs_by_task: dict = {}
            for pr in prs:
                prs_by_task.setdefault(pr.get("task"), []).append(pr)
            for t in tasks:
                t["comments"] = by_task.get(t["id"], [])
                t["prs"] = prs_by_task.get(t["id"], [])
                t["description"] = _safe(task_description, e, t["id"], default="")
            agents = _safe(_read_agents, root, default=[])
            comp = _safe(_read_competence, root, default={})
            roster = _safe(team, e, default={}) or {}      # per-agent audit rollup, read ONCE
            for a in agents:
                a["competence"] = comp.get(a["name"])     # MDLP competence, or None
                r = roster.get(a["name"], {})
                a["stats"] = {"done": r.get("tasks_done", 0), "open": r.get("open", 0),
                              "last_active": r.get("last_active", "")}
            squads = _safe(_read_squads, root, default=[])
            autos = _safe(_read_autopilots, root, default=[])
            _due = set(_safe(autopilot_due, e, default=[]) or [])  # computed once for all autopilots
            for ap in autos:                                  # attach last_run/next_due (cheap)
                _runs = _safe(autopilot_runs, e, ap["name"], default=[]) or []
                ap["last_run"] = _runs[-1].get("ts", "") if _runs else ""
                ap["next_due"] = ap["name"] in _due
            skills = _safe(_read_skills, root, default=[])
            activity = _safe(_read_activity, root, default=[])
            s = {**s, "tasks": tasks, "agents": agents, "squads": squads,
                 "autopilots": autos, "skills": skills, "activity": activity}
            for t in tasks:
                flat["tasks"].append({**t, "project": s["name"]})
            for a in agents:
                flat["agents"].append({**a, "project": s["name"]})
            for sq in squads:
                flat["squads"].append({**sq, "project": s["name"]})
            for ap in autos:
                flat["autopilots"].append({**ap, "project": s["name"]})
            for sk in skills:
                flat["skills"].append({**sk, "project": s["name"]})
            for ac in activity:
                flat["activity"].append({**ac, "project": s["name"]})
        projects.append(s)
    counts: dict = {}
    for t in flat["tasks"]:
        counts[t["assignee"]] = counts.get(t["assignee"], 0) + 1
    for a in flat["agents"]:
        a["tasks"] = counts.get(a["name"], 0)
    flat["activity"].sort(key=lambda x: x.get("ts", ""), reverse=True)
    flat["activity"] = flat["activity"][:60]
    open_tasks = sum(1 for t in flat["tasks"] if t["status"] not in ("Done", "Dropped"))
    by_status = {sec: sum(1 for t in flat["tasks"] if t["status"] == sec) for sec in TASK_SECTIONS}
    totals = {
        "projects": len(projects), "open_tasks": open_tasks,
        "blocked": by_status.get("Blocked", 0), "done": by_status.get("Done", 0),
        "agents": len(flat["agents"]), "squads": len(flat["squads"]),
        "autopilots": len(flat["autopilots"]), "skills": len(flat["skills"]),
        "unread": total_unread,
        "by_status": by_status,
    }
    return {"generated": _now_iso(), "app_version": _app_version(),
            "projects": projects, "totals": totals, **flat}


def render_app(model: dict | None = None) -> str:
    """The full dashboard SPA with the live model injected. Reads the HTML asset
    each call and substitutes the data placeholder — no build step."""
    model = app_model() if model is None else model
    data = json.dumps(model).replace("</", "<\\/")  # safe inside <script>
    return _DASHBOARD_HTML.read_text(encoding="utf-8").replace("/*__MODEL__*/null", data)


# --- the conductor: autonomous fleet management -----------------------------
# One central overseer over ALL registered projects (vs. N per-project daemons).
# A "tick" refreshes status, optionally triggers evolves where there's new session
# activity, regenerates the dashboard, and writes a fleet digest. Deterministic and
# safe by default (--evolve is the opt-in that launches each project's headless run).

def _load_state() -> dict:
    if STATE.exists():
        try:
            return json.loads(STATE.read_text())
        except (ValueError, OSError):
            return {}
    return {}


def _save_state(s: dict) -> None:
    _ensure_config()
    STATE.write_text(json.dumps(s, indent=2))


def transcript_dir(path: str) -> Path:
    """Where Claude stores this project's session transcripts (Code + Cowork)."""
    enc = str(Path(path)).replace("/", "-").replace(" ", "-")
    return HOME / ".claude" / "projects" / enc


def _newest_transcript_mtime(path: str) -> float:
    td = transcript_dir(path)
    if not td.exists():
        return 0.0
    return max((f.stat().st_mtime for f in td.glob("*.jsonl")), default=0.0)


def _count_blocked_tasks(board: str) -> int:
    blocked, in_blocked = 0, False
    for line in board.splitlines():
        if line.startswith("## Blocked"):
            in_blocked = True
        elif line.startswith("## "):
            in_blocked = False
        if in_blocked and line.strip().startswith("| T-"):
            blocked += 1
    return blocked


def _count_unassigned_backlog(tasks: list[dict]) -> int:
    """How many Backlog tasks have no real teammate yet (assignee @you / —). These
    are the tasks a headless dispatch run would route to specialists. Takes an already-parsed
    board so the conduct loop doesn't re-read tasks/BOARD.md."""
    return sum(1 for t in tasks
               if t["status"] == "Backlog" and t["assignee"] in ("@you", "—"))


def conduct(trigger_evolve: bool = False, dispatch: bool = False,
            autopilots: bool = False) -> dict:
    """Run one fleet tick across all registered projects. Returns a summary.

    With dispatch=True, additionally spawn each project's headless dispatcher (dispatch_project)
    for any project that has >=1 unassigned Backlog task, so the squad actually works the board.
    With autopilots=True, fire each non-paused project's DUE autopilots (autopilot_run, source
    "schedule"). One project's dispatch/autopilot failure never aborts the tick."""
    if FLEET_DISABLED.exists():
        return {"disabled": True, "projects": []}
    state = _load_state()
    seen = state.setdefault("seen", {})
    results = []
    dispatched: list[str] = []
    autopilots_fired: list[str] = []
    for e in load_registry():
        s = project_status(e)
        issues, action = [], "ok"
        if not s.get("exists"):
            issues.append("missing repo")
            results.append({"name": e["name"], "action": "skipped", "issues": issues})
            continue
        if s["daemon"] == "paused":
            issues.append("daemon paused")
        if not s["profiled"]:
            issues.append("unprofiled")
        board_tasks = _parse_board(_read(Path(e["path"]), "tasks/BOARD.md"))
        blocked = sum(1 for t in board_tasks if t["status"] == "Blocked")
        if blocked:
            issues.append(f"{blocked} blocked task(s)")

        has_new = _newest_transcript_mtime(e["path"]) > seen.get(e["path"], 0)
        if trigger_evolve and has_new and s["daemon"] != "paused" \
                and (Path(e["path"]) / "scripts" / "evolve.sh").exists():
            try:
                evolve(e)
                action = "evolve triggered"
                seen[e["path"]] = _newest_transcript_mtime(e["path"])
            except (OSError, FileNotFoundError) as ex:
                issues.append(f"evolve failed: {ex}")
        elif trigger_evolve and not has_new:
            action = "no new activity"

        if dispatch and s["daemon"] != "paused" and _count_unassigned_backlog(board_tasks) > 0:
            try:
                dispatch_project(e)
                dispatched.append(e["name"])
                issues.append("dispatched")
            except (OSError, FileNotFoundError) as ex:
                issues.append(f"dispatch failed: {ex}")

        if autopilots and s["daemon"] != "paused":
            for ap_name in autopilot_due(e):
                try:
                    autopilot_run(e, ap_name, source="schedule")
                    autopilots_fired.append(f"{e['name']}:{ap_name}")
                    issues.append(f"autopilot {ap_name} fired")
                except (OSError, ValueError, FileNotFoundError) as ex:
                    issues.append(f"autopilot {ap_name} failed: {ex}")
        results.append({"name": e["name"], "action": action, "issues": issues})

    write_dashboard()
    state["last_tick"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    _save_state(state)
    _write_fleet_log(results, state["last_tick"], trigger_evolve)
    return {"disabled": False, "ts": state["last_tick"], "projects": results,
            "dispatched": dispatched, "autopilots_fired": autopilots_fired}


def _write_fleet_log(results: list[dict], ts: str, evolved: bool) -> None:
    _ensure_config()
    acted = [r for r in results if r["action"] == "evolve triggered"]
    issues = [r for r in results if r["issues"]]
    lines = [f"## {ts} — fleet tick ({'evolve' if evolved else 'status-only'})",
             f"- Projects: {len(results)} · evolved: {len(acted)} · with issues: {len(issues)}"]
    for r in results:
        bits = r["action"]
        if r["issues"]:
            bits += " — " + "; ".join(r["issues"])
        lines.append(f"  - {r['name']}: {bits}")
    entry = "\n".join(lines) + "\n\n"
    prev = FLEET_LOG.read_text(encoding="utf-8") if FLEET_LOG.exists() else "# Fleet log — autonomous conductor digest\n\n"
    head, _, tail = prev.partition("\n\n")
    FLEET_LOG.write_text(head + "\n\n" + entry + tail, encoding="utf-8")


# --- task lifecycle (B-015): real transitions over tasks/BOARD.md -------------
# Drives a project's board through Backlog → Assigned → In Progress → Blocked →
# Review → Done | Dropped. EVERY transition is logged to that project's
# audit.jsonl as an S_t → A → S_{t+1} event — the file-native canonical source
# the learning-pathway (MDLP) Phase 1 ingests. The board markdown stays human-
# readable; the audit log is the structured event stream.

TASK_SECTIONS = ["Backlog", "Assigned", "In Progress", "Blocked", "Review", "Done", "Dropped"]
PRIORITIES = ["Urgent", "High", "Medium", "Low"]   # issue priority (default Medium)
_DUE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}\Z")       # due date is a plain YYYY-MM-DD string (or "")


def _board_path(entry: dict) -> Path:
    return Path(entry["path"]) / "tasks" / "BOARD.md"


def _now_iso() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")


def _parse_board(text: str) -> list[dict]:
    """Parse the kanban board. Columns: ID | Title | Assignee | Priority | Labels | Due. Priority,
    Labels and Due are optional — older 3/4/5-column rows parse fine (priority→Medium, labels→[],
    due→"")."""
    tasks, section = [], None
    for line in text.splitlines():
        h = re.match(r"^##\s+(.+?)\s*$", line)
        if h:
            section = h.group(1).strip()
            continue
        if section not in TASK_SECTIONS or not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or not re.match(r"^T-\d+$", cells[0]):
            continue
        prio = cells[3] if len(cells) > 3 else ""
        labels_raw = cells[4] if len(cells) > 4 else ""
        due_raw = cells[5] if len(cells) > 5 else ""
        tasks.append({
            "id": cells[0],
            "title": cells[1] if len(cells) > 1 else "",
            "assignee": (cells[2] if len(cells) > 2 else "") or "—",
            "status": section,
            "priority": prio if prio in PRIORITIES else "Medium",
            "labels": [x.strip() for x in labels_raw.split(",") if x.strip()],
            "due": due_raw if _DUE_RE.match(due_raw) else "",
        })
    return tasks


def _render_board(tasks: list[dict]) -> str:
    out = ["# Task board", "",
           "The team's shared work queue. Lifecycle: Backlog → Assigned → In Progress → "
           "Blocked → Review → Done (or Dropped). Assignee = an agent (teammate) or @you.",
           "", "> Driven by `turing task …` / the `turing_task_*` MCP tools, or edit rows directly. "
           "Every move is logged to .claude/memory/audit.jsonl.", ""]
    for sec in TASK_SECTIONS:
        out += [f"## {sec}", "| ID | Title | Assignee | Priority | Labels | Due |",
                "|---|---|---|---|---|---|"]
        rows = [t for t in tasks if t["status"] == sec]
        for t in rows:
            labels = ", ".join(t.get("labels", []))
            out.append(f"| {t['id']} | {t['title']} | {t['assignee']} | "
                       f"{t.get('priority', 'Medium')} | {labels} | {t.get('due', '')} |")
        if not rows and sec == "Backlog":
            out.append("| _none yet_ | | | | | |")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def _next_task_id(tasks: list[dict]) -> str:
    nums = [int(t["id"][2:]) for t in tasks if t["id"][2:].isdigit()]
    return f"T-{(max(nums) + 1) if nums else 1:03d}"


def _log_transition(entry: dict, task_id: str, frm: str, to: str, agent: str) -> None:
    audit = Path(entry["path"]) / ".claude" / "memory" / "audit.jsonl"
    audit.parent.mkdir(parents=True, exist_ok=True)
    rec = {"ts": _now_iso(), "agent": agent or "—", "task": task_id,
           "action": "transition", "from": frm, "to": to}
    with open(audit, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")


def task_list(entry: dict) -> list[dict]:
    return _parse_board(_read(Path(entry["path"]), "tasks/BOARD.md"))


def _find_task(tasks: list[dict], task_id: str) -> dict:
    for t in tasks:
        if t["id"] == task_id:
            return t
    raise ValueError(f"no task {task_id}")


def _norm_due(due: str) -> str:
    """Normalize/validate a due date: '' clears it, otherwise it must be a real YYYY-MM-DD
    calendar date. Format AND calendar validity are checked (so '2026-13-99' is rejected,
    not just stored)."""
    due = (due or "").strip()
    if not due:
        return due
    if not _DUE_RE.match(due):
        raise ValueError("due must be a YYYY-MM-DD date (or empty to clear)")
    try:
        datetime.date.fromisoformat(due)
    except ValueError:
        raise ValueError("due must be a real YYYY-MM-DD calendar date (or empty to clear)")
    return due


def task_add(entry: dict, title: str, assignee: str = "@you",
             priority: str = "Medium", labels: list | None = None,
             due: str = "") -> dict:
    tasks = task_list(entry)
    tid = _next_task_id(tasks)
    status = "Backlog" if (not assignee or assignee in ("@you", "—", "Backlog")) else "Assigned"
    rec = {"id": tid, "title": title, "assignee": assignee or "@you", "status": status,
           "priority": priority if priority in PRIORITIES else "Medium",
           "labels": [x.strip() for x in (labels or []) if str(x).strip()],
           "due": _norm_due(due)}
    tasks.append(rec)
    _board_path(entry).write_text(_render_board(tasks), encoding="utf-8")
    _log_transition(entry, tid, "∅", status, assignee)
    return rec


def task_set(entry: dict, task_id: str, priority: str | None = None,
             labels: list | None = None, due: str | None = None) -> dict:
    """Set a task's priority, labels and/or due date (issue-richness). Leaves the others
    untouched; pass due="" to clear an existing due date."""
    tasks = task_list(entry)
    t = _find_task(tasks, task_id)
    if priority is not None:
        if priority not in PRIORITIES:
            raise ValueError(f"priority must be one of {PRIORITIES}")
        t["priority"] = priority
    if labels is not None:
        t["labels"] = [x.strip() for x in labels if str(x).strip()]
    if due is not None:
        t["due"] = _norm_due(due)
    _board_path(entry).write_text(_render_board(tasks), encoding="utf-8")
    return {"id": task_id, "priority": t.get("priority", "Medium"),
            "labels": t.get("labels", []), "due": t.get("due", "")}


def task_move(entry: dict, task_id: str, status: str) -> dict:
    if status not in TASK_SECTIONS:
        raise ValueError(f"status must be one of {TASK_SECTIONS}")
    tasks = task_list(entry)
    t = _find_task(tasks, task_id)
    frm, t["status"] = t["status"], status
    _board_path(entry).write_text(_render_board(tasks), encoding="utf-8")
    _log_transition(entry, task_id, frm, status, t["assignee"])
    return {"id": task_id, "from": frm, "to": status}


def task_assign(entry: dict, task_id: str, assignee: str) -> dict:
    tasks = task_list(entry)
    t = _find_task(tasks, task_id)
    frm = t["status"]
    t["assignee"] = assignee
    if t["status"] == "Backlog":
        t["status"] = "Assigned"
    _board_path(entry).write_text(_render_board(tasks), encoding="utf-8")
    _log_transition(entry, task_id, frm, t["status"], assignee)
    if assignee == "@you":                              # a task landing on YOU is action-required
        _notify(entry, "assigned", "action_required",
                f"Assigned to you: {task_id} {t.get('title', '')}".rstrip(), ref=task_id)
    return {"id": task_id, "assignee": assignee, "status": t["status"]}


def _comments_path(entry: dict) -> Path:
    return Path(entry["path"]) / "tasks" / "comments.jsonl"


def _task_doc_path(entry: dict, task_id: str) -> Path:
    return Path(entry["path"]) / "tasks" / f"{task_id}.md"


def task_description(entry: dict, task_id: str) -> str:
    """The task's Markdown description — the body of tasks/<id>.md ('' if none). Tolerant."""
    p = _task_doc_path(entry, task_id)
    try:
        return p.read_text(encoding="utf-8") if p.exists() else ""
    except OSError:
        return ""


def task_set_description(entry: dict, task_id: str, text: str) -> dict:
    """Set a task's Markdown description (writes tasks/<id>.md). Validates the task exists."""
    _find_task(task_list(entry), task_id)             # raises ValueError on unknown task
    p = _task_doc_path(entry, task_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text or "", encoding="utf-8")
    return {"id": task_id, "description": text or ""}


def task_comments(entry: dict, task_id: str | None = None) -> list[dict]:
    """Read the issue activity thread (file-native, append-only tasks/comments.jsonl).
    Missing file → no comments (backward compatible). Optionally filter to one task."""
    out = []
    for line in _read(Path(entry["path"]), "tasks/comments.jsonl").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if task_id is None or rec.get("task") == task_id:
            out.append(rec)
    return out


def task_comment(entry: dict, task_id: str, body: str, author: str = "@you") -> dict:
    """Append a comment to a task's activity thread — a collaboration primitive,
    file-native. Validates the task exists; the @mention in the body is what re-triggers a
    teammate. Persists to tasks/comments.jsonl and logs a 'comment' event to audit.jsonl."""
    body = (body or "").strip()
    if not body:
        raise ValueError("comment body must not be empty")
    _find_task(task_list(entry), task_id)             # raises ValueError on unknown task
    rec = {"ts": _now_iso(), "task": task_id, "author": (author or "@you").strip() or "@you",
           "body": body}
    cp = _comments_path(entry)
    cp.parent.mkdir(parents=True, exist_ok=True)
    with open(cp, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    audit = Path(entry["path"]) / ".claude" / "memory" / "audit.jsonl"
    audit.parent.mkdir(parents=True, exist_ok=True)
    with open(audit, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": rec["ts"], "agent": rec["author"], "task": task_id,
                            "action": "comment"}) + "\n")
    mentions = {m.lower() for m in re.findall(r"@([A-Za-z][\w-]*)", body)}
    if "you" in mentions:                                # an @mention of YOU is attention-worthy
        _notify(entry, "mention", "attention",
                f"{rec['author']} mentioned you on {task_id}", ref=task_id)
    return rec


# --- inbox (Phase 5): a real notification hub for @you ------------------------
# A notification is an event TARGETING @you (single-user, Claude-deep). The core
# actions that already exist EMIT them (best-effort — a notify failure never breaks
# the action). The event log (.claude/memory/inbox.jsonl) is APPEND-ONLY; read-state
# lives separately in .claude/memory/inbox-read.json (a JSON list of ids) so the log
# stays append-only. Severity ∈ {action_required, attention, info}.

_NOTIFY_SEVERITIES = ("action_required", "attention", "info")


def _inbox_path(entry: dict) -> Path:
    return Path(entry["path"]) / ".claude" / "memory" / "inbox.jsonl"


def _inbox_read_path(entry: dict) -> Path:
    return Path(entry["path"]) / ".claude" / "memory" / "inbox-read.json"


def _notify(entry: dict, ntype: str, severity: str, title: str, ref: str | None = None) -> None:
    """Append one notification targeting @you to .claude/memory/inbox.jsonl. BEST-EFFORT: any
    failure is swallowed so an emit can never break the action that triggered it. The id is a
    string (ts + ":" + type + ":" + ref); ts is at second-resolution, so two emits of the same
    type+ref within one wall-clock second share an id. inbox()/_unread_count collapse on id
    (newest kept), so same-id re-emits surface as a single item."""
    try:
        if severity not in _NOTIFY_SEVERITIES:
            severity = "info"
        ts = _now_iso()
        nid = f"{ts}:{ntype}:{ref or ''}"
        rec = {"id": nid, "ts": ts, "type": ntype, "severity": severity, "title": title,
               "ref": ref or ""}
        ip = _inbox_path(entry)
        ip.parent.mkdir(parents=True, exist_ok=True)
        with open(ip, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    except Exception:
        pass


def _inbox_read_ids(entry: dict) -> set:
    """The set of notification ids marked read (.claude/memory/inbox-read.json — a JSON list).
    Tolerant: a missing/garbled file → empty set (backward compatible)."""
    raw = _read(Path(entry["path"]), ".claude/memory/inbox-read.json")
    if not raw:
        return set()
    try:
        data = json.loads(raw)
    except ValueError:
        return set()
    return set(data) if isinstance(data, list) else set()


def inbox(entry: dict, unread_only: bool = False) -> list[dict]:
    """The notification hub for @you, newest first. Reads the append-only inbox.jsonl (tolerant
    → []) and attaches a "read" bool computed from the separate inbox-read.json id-set.
    unread_only filters to the unread items."""
    read_ids = _inbox_read_ids(entry)
    out = []
    for line in _read(Path(entry["path"]), ".claude/memory/inbox.jsonl").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        rec["read"] = rec.get("id") in read_ids
        if unread_only and rec["read"]:
            continue
        out.append(rec)
    out.sort(key=lambda x: x.get("ts", ""), reverse=True)
    # Collapse same-id re-emits (second-resolution ids can repeat): newest-first order means
    # the first occurrence of each id is the one we keep.
    deduped, seen = [], set()
    for rec in out:
        nid = rec.get("id")
        if nid is not None and nid in seen:
            continue
        if nid is not None:
            seen.add(nid)
        deduped.append(rec)
    return deduped


def inbox_mark_read(entry: dict, ids=None) -> dict:
    """Mark notifications read. ids None or "all" → mark every current inbox id; otherwise mark
    the given list. Persists the UNION to inbox-read.json (the append-only log is untouched).
    Returns {"unread": <count after>}."""
    current = [r.get("id") for r in inbox(entry) if r.get("id")]
    if ids is None or ids == "all":
        to_mark = set(current)
    else:
        # A bare string would iterate character-by-character; treat a single id as a 1-list.
        if isinstance(ids, str):
            ids = [ids]
        to_mark = {str(i) for i in (ids or [])}
    union = _inbox_read_ids(entry) | to_mark
    rp = _inbox_read_path(entry)
    rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(json.dumps(sorted(union)), encoding="utf-8")
    return {"unread": sum(1 for nid in current if nid not in union)}


def _unread_count(entry: dict) -> int:
    """Count of unread inbox items for a project (O(reads): one inbox.jsonl + one read-set).
    Collapses same-id re-emits so the badge agrees with the deduped inbox() panel."""
    read_ids = _inbox_read_ids(entry)
    seen, n = set(), 0
    for line in _read(Path(entry["path"]), ".claude/memory/inbox.jsonl").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        nid = rec.get("id")
        if nid is not None and nid in seen:
            continue
        if nid is not None:
            seen.add(nid)
        if nid not in read_ids:
            n += 1
    return n


# --- teammate profiles (B-018): roll up audit.jsonl into per-agent stats ------
# A teammate profile is the cheap, file-native rollup of one agent's track record:
# how many tasks it has driven to Done, how many are open on it right now, when it
# was last active, and a few recent transitions. Built by folding the canonical
# audit.jsonl transition stream (the same events _log_transition appends) over the
# current board. Pure read, tolerant of a missing audit log — never mutates anything.

def _audit_transitions(root: Path) -> list[dict]:
    """The transition events from a project's audit.jsonl (the canonical S_t→A→S_{t+1}
    stream), in order. Tolerant: a missing/garbled log → [] (backward compatible). Only
    rows with action == 'transition' (comment/other events are skipped)."""
    out = []
    for rec in _read_jsonl(root, ".claude/memory/audit.jsonl"):
        if rec.get("action") == "transition":
            out.append(rec)
    return out


def team(entry: dict) -> dict:
    """Roll up .claude/memory/audit.jsonl into a per-agent profile, keyed by agent name.

    Each value is {tasks_done, open, last_active, recent:[...]}:
      - tasks_done — count of transitions whose `to` == "Done" attributed to that agent;
      - open — tasks currently assigned to that agent on the board and not Done/Dropped;
      - last_active — the newest transition ts for that agent;
      - recent — that agent's most recent transitions (newest first), capped.
    Folds the audit transition stream once over the current board. Tolerant of a missing
    audit.jsonl (→ open-only profiles from the board, or {} if neither has any agent)."""
    root = Path(entry["path"])
    prof: dict = {}

    def _slot(agent: str) -> dict:
        return prof.setdefault(agent, {"tasks_done": 0, "open": 0, "last_active": "", "recent": []})

    for rec in _audit_transitions(root):
        agent = rec.get("agent") or "—"
        ts = rec.get("ts", "")
        s = _slot(agent)
        if rec.get("to") == "Done":
            s["tasks_done"] += 1
        if ts > s["last_active"]:
            s["last_active"] = ts
        s["recent"].append({"ts": ts, "task": rec.get("task", ""),
                            "from": rec.get("from", ""), "to": rec.get("to", "")})
    # open = tasks currently assigned to that agent and not Done/Dropped (from the live board).
    # Only real teammates count: skip pseudo-assignees like "@you" (unassigned/your own load)
    # and "—" (no assignee) so the rollup lists actual agents, not board placeholders.
    for t in _safe(task_list, entry, default=[]) or []:
        a = t.get("assignee") or ""
        if t["status"] not in ("Done", "Dropped") and a and not a.startswith("@") and a != "—":
            _slot(a)["open"] += 1
    for s in prof.values():
        s["recent"].sort(key=lambda x: x.get("ts", ""), reverse=True)
        s["recent"] = s["recent"][:8]
    return prof


def agent_profile(entry: dict, agent: str) -> dict:
    """One teammate's rollup (the `team()` value for a single agent). Validates the agent
    name exactly like chat does (security: a real teammate + a safe filename token — no
    traversal), then returns that agent's profile (zeroed if it has no audit history)."""
    agent = _validate_agent(entry, agent)
    return team(entry).get(agent, {"tasks_done": 0, "open": 0, "last_active": "", "recent": []})


# --- skill auto-harvest (B-019): a Done task becomes a starter SKILL.md --------
# Skill compounding — a finished task that captured a reusable approach is harvested
# into a portable skills/<slug>/SKILL.md so the team gets stronger over time. File-
# native: writes UNDER THE PROJECT (entry path)/skills, never the framework repo, and
# NEVER spawns a headless run. The slug is kebab-cased from the task title and gated to
# a safe filename token (same care as the chat agent-name gate — no path traversal).

_SKILL_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def _skill_slug(title: str) -> str:
    """Kebab-case a task title into a skill slug and gate it to ^[a-z0-9][a-z0-9-]*$.
    Lowercase, non-alnum runs → single '-', trimmed. Traversal-ish titles are REWRITTEN
    to a safe slug, not rejected: '../../etc/passwd' → 'etc-passwd' (dots/slashes collapse
    to '-'), which stays inside skills/ (no traversal). Raises ValueError only when the
    result is empty (e.g. a title with no alnum chars at all)."""
    slug = re.sub(r"[^a-z0-9]+", "-", (title or "").lower()).strip("-")
    if not slug or not _SKILL_SLUG_RE.match(slug):
        raise ValueError(f"cannot derive a safe skill slug from title: {title!r}")
    return slug


def harvest_skill(entry: dict, task_id: str) -> dict:
    """Harvest a DONE task into a starter skills/<slug>/SKILL.md under the PROJECT.

    The task must exist and be Done (else ValueError). slug = kebab-case of the task title,
    sanitized to a safe filename token: traversal-ish titles are rewritten to a safe slug
    (e.g. '../../x' → 'x'), not rejected, and ValueError is raised only on an empty result —
    either way the path stays inside skills/ (no path traversal). Front-
    matter carries name (slug) + description (the task title); the body is a starter playbook
    ("## When to use" / "## How") seeded from the title and the task's comments — a stub for the
    user/skill-smith to refine. Refuses to overwrite an existing skills/<slug>/SKILL.md
    (ValueError). Marks the task harvested with a lightweight comment (author "@you"). File-
    native; NO headless spawn. Returns {"skill": slug, "path": str}."""
    t = _find_task(task_list(entry), task_id)            # raises ValueError on unknown task
    if t["status"] != "Done":
        raise ValueError(f"task {task_id} is not Done (status: {t['status']})")
    slug = _skill_slug(t["title"])
    skill_dir = Path(entry["path"]) / "skills" / slug
    skill_path = skill_dir / "SKILL.md"
    if skill_path.exists():
        raise ValueError(f"skill already exists: skills/{slug}/SKILL.md")
    comments = [c for c in task_comments(entry, task_id)
                if not (c.get("body", "").startswith("skill harvested:"))]
    notes = "\n".join(f"- {c.get('body', '').strip()}" for c in comments if c.get("body", "").strip())
    body = (
        f"---\nname: {slug}\ndescription: {t['title']}\n---\n\n"
        f"# Skill: {t['title']}\n\n"
        f"_Starter playbook harvested from task {task_id}. Refine before relying on it._\n\n"
        f"## When to use\n\n"
        f"When work resembles \"{t['title']}\". (Describe the trigger conditions.)\n\n"
        f"## How\n\n"
        + (f"Captured from the task's activity thread:\n\n{notes}\n"
           if notes else "(Document the reusable steps here.)\n")
    )
    # Write atomically: stage to a temp file in the skill dir, then os.replace into place,
    # so a failed/partial write never leaves a half-written SKILL.md behind.
    skill_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = skill_dir / "SKILL.md.tmp"
    tmp_path.write_text(body, encoding="utf-8")
    os.replace(tmp_path, skill_path)
    task_comment(entry, task_id, f"skill harvested: {slug}", author="@you")
    return {"skill": slug, "path": str(skill_path)}


# --- agent CHAT: a private, sandboxed 1:1 thread with an agent ----------------
# A direct conversation with one teammate, kept OFF the board: chat never touches
# tasks/BOARD.md or audit.jsonl. Persisted file-native to a per-agent jsonl under
# .claude/memory/chats/<agent>.jsonl. Single-user, Claude-deep. The agent name
# becomes part of a filename, so it is validated (exists + safe charset) before any
# path is built — never trust it for path construction (no traversal).

_AGENT_NAME_RE = re.compile(r"^[A-Za-z0-9][\w-]*$")


def _validate_agent(entry: dict, agent: str) -> str:
    """Resolve `agent` to its canonical filename stem and confirm it is a real teammate, then
    return that stem (which is what `_chat_path` keys off). Two ways an agent may be named:
      1. directly by its filename stem — .claude/agents/<agent>.md exists; or
      2. by its frontmatter `name:` — which `_read_agents` (and thus the UI / chat) prefers over
         the stem. If that name differs from the file's stem we must still resolve it to the
         stem, or chat would 400 'no such agent' on a teammate the UI legitimately listed.
    The returned value is always a real file stem, so the display name and the path can never
    diverge. Raises ValueError if the name is unsafe or resolves to no agent.

    Security gate: the result is used to build a chat-store path, so it must be a safe filename
    token (^[A-Za-z0-9][\\w-]*$ — no dots, slashes, or traversal like '../../etc/passwd'). Both
    the input and any resolved stem are re-validated against that pattern."""
    agent = (agent or "").strip()
    if not _AGENT_NAME_RE.match(agent):
        raise ValueError(f"invalid agent name: {agent!r}")
    agents_dir = Path(entry["path"]) / ".claude" / "agents"
    # Fast path: a file literally named <agent>.md.
    if (agents_dir / f"{agent}.md").is_file():
        return agent
    # Fall back to resolving a frontmatter `name:` to its filename stem.
    for p in sorted(agents_dir.glob("*.md")):
        fm = _frontmatter(p.read_text(errors="ignore"))
        if (fm.get("name") or p.stem) == agent:
            stem = p.stem
            if not _AGENT_NAME_RE.match(stem):
                raise ValueError(f"invalid agent name: {stem!r}")
            return stem
    raise ValueError(f"no such agent: {agent}")


def _chat_path(entry: dict, agent: str) -> Path:
    return Path(entry["path"]) / ".claude" / "memory" / "chats" / f"{agent}.jsonl"


def chat_history(entry: dict, agent: str) -> list[dict]:
    """Read the private 1:1 thread with `agent` (.claude/memory/chats/<agent>.jsonl), in order.
    Validates the agent name first; a missing file → [] (backward compatible). Sandboxed: this
    is the chat store only, never the board."""
    agent = _validate_agent(entry, agent)
    out = []
    for line in _read(Path(entry["path"]), f".claude/memory/chats/{agent}.jsonl").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def chat_send(entry: dict, agent: str, body: str, role: str = "user") -> dict:
    """Append one message to the private 1:1 thread with `agent` and return the record. The
    SANDBOXED collaboration primitive: it persists ONLY to .claude/memory/chats/<agent>.jsonl —
    it must NOT touch tasks/BOARD.md or audit.jsonl (chat is off the board by design).
    Validates the agent name (security: filename token) and a non-empty body."""
    agent = _validate_agent(entry, agent)
    body = (body or "").strip()
    if not body:
        raise ValueError("chat body must not be empty")
    rec = {"ts": _now_iso(), "agent": agent, "role": role or "user", "body": body}
    cp = _chat_path(entry, agent)
    cp.parent.mkdir(parents=True, exist_ok=True)
    with open(cp, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


def chat_reply(entry: dict, agent: str) -> dict:
    """Spawn the agent HEADLESS via the claude CLI so it produces its reply to the private
    thread. Mirrors dispatch_project()/enable_daemon(): gate on the claude binary, hard-pause
    gate on the kill-switch, fire-and-forget Popen with output discarded, run in the project.

    The prompt carries the agent's own system prompt (its .claude/agents/<agent>.md, minus the
    INVARIANTS fence) plus the chat history, and instructs it to append its reply (role
    "assistant") to .claude/memory/chats/<agent>.jsonl — staying sandboxed (NOT the board).

    NOTE: a *real* reply needs the daemon OAuth token in ~/.turing-agents/daemon.env
    (launchd/headless can't read the Keychain) — this is integration-tested, not exercised in
    unit tests, which mock the spawn. We only require the `claude` binary on PATH here.
    """
    agent = _validate_agent(entry, agent)
    if shutil.which("claude") is None:
        raise FileNotFoundError("claude CLI not found — needed for a headless chat reply")
    root = Path(entry["path"])
    # Hard pause gate: the kill-switch is authoritative — never spawn a headless run for a
    # paused project (or a paused fleet).
    if (root / ".claude" / "daemon" / "DISABLED").exists() or FLEET_DISABLED.exists():
        return {"replied": False, "reason": "paused"}
    sys_prompt = _agent_system_prompt(root, agent)
    history = chat_history(entry, agent)
    convo = "\n".join(f"{m.get('role', 'user')}: {m.get('body', '')}" for m in history)
    rel = f".claude/memory/chats/{agent}.jsonl"
    prompt = (
        f"You are the '{agent}' agent in a PRIVATE 1:1 chat with the user. This is sandboxed: "
        f"do NOT read or modify tasks/BOARD.md or any task — just converse. Your system prompt "
        f"(authoritative) is below.\n\n--- YOUR SYSTEM PROMPT ---\n{sys_prompt}\n--- END ---\n\n"
        f"Conversation so far:\n{convo}\n\n"
        f"Write your reply, then append it as ONE JSON line to {rel} (relative to the project "
        f'root) with this exact shape: {{"ts": "<iso8601>", "agent": "{agent}", "role": '
        f'"assistant", "body": "<your reply>"}}. Append only — never rewrite existing lines.'
    )
    argv = ["claude", "-p", prompt, "--model", "sonnet", "--permission-mode", "acceptEdits"]
    dset = root / ".claude" / "daemon" / "daemon-settings.json"
    if dset.exists():
        argv += ["--settings", str(dset)]
    subprocess.Popen(
        argv, cwd=str(root),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return {"replied": True, "agent": agent}


def _agent_system_prompt(root: Path, agent: str) -> str:
    """The agent's .claude/agents/<agent>.md body with any '## INVARIANTS (do not edit)' fence
    stripped (we never surface or let a headless run act on INVARIANTS). UTF-8, tolerant."""
    text = _read(root, f".claude/agents/{agent}.md")
    out, skipping = [], False
    for line in text.splitlines():
        if re.match(r"^##\s+INVARIANTS\b", line):
            skipping = True
            continue
        if skipping and line.startswith("## "):
            skipping = False
        if not skipping:
            out.append(line)
    return "\n".join(out).strip()


# --- autopilots (Phase 4): recurring agent routines that actually fire ---------
# Definitions live in autopilots/<name>.md (name/agent/cadence/enabled/mode header
# then the prompt body); _read_autopilots is the single parse (header + mode + body).
# Here we add cadence math, a run-history store, manual + scheduled firing, and the
# conduct hook. File-native: run history is .claude/memory/autopilot-runs.jsonl
# (one JSON line per run). Two modes: create_issue (queue a board task — the default)
# and run_only (spawn the agent headless, same gated pattern as dispatch_project).

_AUTOPILOT_MODES = ("create_issue", "run_only")


def autopilot_runs(entry: dict, name: str | None = None) -> list[dict]:
    """Read the autopilot run-history store (.claude/memory/autopilot-runs.jsonl), one record
    per run, in order. Missing file → [] (backward compatible). Optionally filter to one
    autopilot by name."""
    out = []
    for line in _read(Path(entry["path"]), ".claude/memory/autopilot-runs.jsonl").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if name is None or rec.get("autopilot") == name:
            out.append(rec)
    return out


def _parse_cadence(s: str) -> int | None:
    """Cadence string → seconds. Supports "30m"/"12h"/"7d"/"1w" (m/h/d/w units). Invalid or
    empty → None (which means 'no cadence' — treated as never-due by autopilot_due)."""
    m = re.match(r"^\s*(\d+)\s*([mhdw])\s*$", (s or "").lower())
    if not m:
        return None
    n = int(m.group(1))
    unit = {"m": 60, "h": 3600, "d": 86400, "w": 604800}[m.group(2)]
    return n * unit


def _find_autopilot(root: Path, name: str) -> dict | None:
    """Find the autopilot named `name` and return its full definition. A thin lookup over
    _read_autopilots (the single parse) — same name derivation, same read encoding, no
    duplicated regex. Returns None if not found."""
    for ap in _read_autopilots(root):
        if ap["name"] == name:
            return {**ap, "mode": (ap.get("mode") or "").lower() or "create_issue"}
    return None


def _record_autopilot_run(entry: dict, rec: dict) -> dict:
    runs = Path(entry["path"]) / ".claude" / "memory" / "autopilot-runs.jsonl"
    runs.parent.mkdir(parents=True, exist_ok=True)
    with open(runs, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


def autopilot_run(entry: dict, name: str, source: str = "manual") -> dict:
    """Fire one autopilot now and record the run. `source` is "manual" (UI/CLI "Run now") or
    "schedule" (the conduct cadence tick). Behavior by mode (default create_issue):
      - create_issue → queue a board task (task_add) assigned to the autopilot's agent. The
        title is the autopilot name (with {{date}} replaced by today's local YYYY-MM-DD).
      - run_only → spawn the agent HEADLESS via the SAME gated pattern as dispatch_project
        (claude-CLI gate + kill-switch pause gate + fire-and-forget Popen), no board task.
    A run record is appended to .claude/memory/autopilot-runs.jsonl. Raises ValueError if the
    autopilot is unknown, or if a scheduled run targets a disabled autopilot."""
    root = Path(entry["path"])
    ap = _find_autopilot(root, name)
    if ap is None:
        raise ValueError(f"no such autopilot: {name}")
    if not ap.get("enabled", True) and source == "schedule":
        raise ValueError(f"autopilot disabled: {name}")
    mode = ap.get("mode", "create_issue")
    if mode not in _AUTOPILOT_MODES:
        mode = "create_issue"
    agent = ap.get("agent", "") or "@you"
    # local clock, to agree with _now_iso() run records + autopilot_due cadence math (both naive-local)
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    base = {"ts": _now_iso(), "autopilot": name, "source": source, "mode": mode}

    if mode == "run_only":
        # headless run — gated EXACTLY like dispatch_project (claude binary + pause kill-switch).
        if shutil.which("claude") is None:
            # Record a failed run FIRST so the cadence resets — otherwise autopilot_due() would
            # keep returning this autopilot every tick, re-firing the notify on every tick and
            # growing inbox.jsonl unbounded on a misconfigured (no-claude) daemon host.
            _record_autopilot_run(entry, {**base, "status": "failed",
                                          "detail": "claude CLI not found"})
            _notify(entry, "failed", "attention",
                    f"Autopilot {name} failed: claude CLI not found", ref=name)
            raise FileNotFoundError("claude CLI not found — needed for a headless autopilot run")
        if (root / ".claude" / "daemon" / "DISABLED").exists() or FLEET_DISABLED.exists():
            return _record_autopilot_run(entry, {**base, "status": "skipped", "detail": "paused"})
        instruction = ap.get("prompt", "").replace("{{date}}", today)
        prompt = (
            f"You are running the '{name}' autopilot (a recurring routine) for this project as a "
            f"headless background process. First read CLAUDE.md and, if it names one, "
            f".claude/agents/{agent}.md, then do exactly what the routine instructs. Respect every "
            f"INVARIANTS fence and never invent scope. If .claude/daemon/DISABLED exists, exit "
            f"immediately.\n\n--- ROUTINE ---\n{instruction}\n--- END ---"
        )
        argv = ["claude", "-p", prompt, "--model", "sonnet", "--permission-mode", "acceptEdits"]
        dset = root / ".claude" / "daemon" / "daemon-settings.json"
        if dset.exists():
            argv += ["--settings", str(dset)]
        subprocess.Popen(
            argv, cwd=str(root),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        return _record_autopilot_run(entry, {**base, "status": "running",
                                             "detail": f"spawned {agent} headless"})

    # default mode: create_issue — queue a board task for the autopilot's agent.
    title = name.replace("{{date}}", today)
    t = task_add(entry, title, assignee=agent)
    return _record_autopilot_run(entry, {**base, "status": "issue_created",
                                         "detail": f"{t['id']} → {t['assignee']}"})


def autopilot_due(entry: dict) -> list[str]:
    """Names of enabled autopilots whose cadence has elapsed since their last run. Computed
    from the last run ts in autopilot-runs.jsonl vs _parse_cadence(cadence). A never-run
    autopilot (with a valid cadence) is due; one with no/invalid cadence is never due."""
    root = Path(entry["path"])
    now = datetime.datetime.now()
    due = []
    for ap in _read_autopilots(root):
        if not ap.get("enabled", True):
            continue
        secs = _parse_cadence(ap.get("cadence", ""))
        if secs is None:
            continue
        runs = autopilot_runs(entry, ap["name"])
        if not runs:
            due.append(ap["name"])
            continue
        last_ts = runs[-1].get("ts", "")
        try:
            last = datetime.datetime.fromisoformat(last_ts)
            if last.tzinfo is not None:        # tolerate a tz-aware ts (hand-edit / other tool)
                last = last.replace(tzinfo=None)
            elapsed = (now - last).total_seconds()
        except (ValueError, TypeError):
            due.append(ap["name"])
            continue
        if elapsed >= secs:
            due.append(ap["name"])
    return due
