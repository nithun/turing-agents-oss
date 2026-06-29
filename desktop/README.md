# Turing Agents — desktop app (macOS)

A native macOS window over the **same** dashboard the browser `turing serve` shows —
"one more surface over the same engine," not a rewrite. It runs `app/core/serve.py`
**in-process** (no separate sidecar, no Rust, no build step) and loads it in a system
WKWebView window. SSE live-push and the board POST API work unchanged.

> Parked, optional surface on branch **`desktop-mac`** (like `platform-alpha`). The core
> stays pure-stdlib; nothing on `main` depends on this to run.

## Run it (dev — what you get today)

```bash
pip install -r desktop/requirements.txt     # pywebview (pure Python; system WKWebView)
python -m desktop                            # opens a native window on the live board
```
## Every UI feature — natively

Because the window loads the **same `dashboard.html`** over the in-process server (a
WKWebView *is* a browser pointed at `http://127.0.0.1:<port>/`), the desktop app has the
**full UI, with nothing stripped** — verified by `tests/test_desktop.py`:

- all **12 views** — Board (kanban), My Tasks, Projects, Agents, Squads, Autopilots, Usage,
  Runtimes, **Stores**, Skills, Activity/Inbox, Settings;
- the **⌘K command palette**, the **task/agent detail drawers**, the collapsible sidebar;
- **live SSE updates** (the board refreshes itself when files change) and **board
  move/assign** round-tripping to `BOARD.md` via the POST API;
- **light/dark themes** — and the app **follows your macOS system appearance** automatically
  (synced on load via `data-theme`, without forking the shared asset).

It is the exact same surface as the browser `turing serve`, in a native window.

## First-run setup wizard

On first launch (until completed — gated by `~/.turing-agents/.setup-complete`) the app opens a
short wizard. It's **generic and multi-project** — the app is a fleet control plane, not bound
to any one repo. Steps:

1. **Welcome.**
2. **Your projects** — it **discovers the projects you've already opened in Claude Code / Cowork**
   (from `~/.claude/projects/`, resolving each real path from its transcript) and flags which are
   already Turing-enabled vs plain. Pick any to set up: **plain folders get the framework grafted
   in** (`CLAUDE.md` + `.claude/agents` + the **hooks** + clean memory/board), **Turing folders
   just join your fleet**. That graft *is* the Claude↔Turing integration — there's no API binding;
   it's the files Claude Code already auto-honors (CLAUDE.md, agents, SessionStart/Stop hooks).
3. **Learning stores** — Embedded (default, zero-infra) or install the 5-store hybrid.
4. **24/7 learning** — paste a `claude setup-token` token to enable the background curator
   (writes `~/.turing-agents/daemon.env`, chmod 600). Optional — skip to stay in-session only.
5. **Connect Claude** — how to add the control-plane MCP for fleet commands inside a session
   (`app/mcp/SETUP.md`).

Re-run anytime from **Settings → Run setup wizard**.

## MDLP data stores — self-installing on launch

The optional learning layer (MDLP) runs on a **zero-infra embedded tier** by default
(SQLite + in-proc) — the window always opens on it, nothing to install. To scale, the
desktop app provisions the **full 5-store hybrid** (PostgreSQL · MongoDB · Qdrant · Neo4j ·
Redis) via **Homebrew**:

- **On launch it silently self-installs** any *missing* store, in a **background thread** —
  the window opens immediately on the embedded floor while databases come up behind it. It's
  **idempotent** (only installs what's absent) and writes its DSNs to `~/.turing-agents/mdlp.toml`.
- **For a store you already run**, open the **Stores** view and enter its connection details
  (DSN) — the app points that role at your instance instead of installing a second one.
- The **Stores** view shows per-role status (embedded / installed / running / connected), an
  **Install all 5** button, a live **install log**, and a **Revert to embedded** action.

The boundary is intact: `app/` never imports `mdlp` — provisioning is a shell-out to
`mdlp/setup-stores.sh`, status is `python -m mdlp.cli stores --json`, and config is plain file
IO on `mdlp.toml`. Install runs only when a real window launches (not in headless/CI).

**Opt out of the silent install** (stay on embedded): set `TURING_NO_AUTO_PROVISION=1`, or
`touch ~/.turing-agents/.no-auto-provision`. A brew-installed local service is undoable with
`brew services stop <name>`. With no Homebrew present, auto-install is skipped cleanly.

## Why pywebview here (and where Tauri fits)

The handover plan chose **Tauri** (Rust shell + PyInstaller sidecar). That needs a Rust
toolchain + a packaged sidecar binary and produces a signed, notarized distributable — the
right tool for **shipping a `.app` to other people**. This build instead uses **pywebview**
because it:
- needs **no Rust** and **no build step** (fits the project's pure-Python ethos),
- runs the engine **in-process** (no PyInstaller sidecar to package/sign/notarize),
- **builds and runs today** with one `pip install`.

So: **pywebview for the runnable dev app now; Tauri for the signed public distributable
later** (when you want code-signing + auto-update + a downloadable DMG). Both load the same
`http://127.0.0.1:<port>/` from `serve.py`, so the frontend is identical.

## Ship it as a standalone Mac app (install like Claude Desktop)

One command produces a self-contained `Turing Agents.app` — its own Python runtime + the
control plane + the full dashboard + the framework template + MDLP (embedded). No clone,
no `pip`, no Docker for the person who installs it.

```bash
bash desktop/build.sh        # -> "dist/Turing Agents.app"  (+ dist/Turing-Agents.dmg)
```

Then:
- **Use it yourself:** right-click `Turing Agents.app` → **Open** (once) to trust it, then
  drag it to `/Applications`. (Unsigned apps need this one-time Gatekeeper bypass.)
- **Share it so it opens cleanly on *other* Macs:** code-sign + notarize it — needs an
  **Apple Developer ID** ($99/yr), exactly like Claude Desktop. `build.sh` prints the
  `codesign` / `notarytool` / `stapler` commands.

### Three honest constraints
1. **Agents run on Claude Code.** The `.app` is the dashboard / control plane / MDLP
   analytics. *Executing or evolving* an agent calls the `claude` CLI, so the user installs
   **Claude Code** once. Everything else (view/manage projects, drive the board, see
   competence) works without it.
2. **Signing is required to share.** Unsigned = right-click-Open on your own Mac;
   notarized = opens cleanly for everyone (Developer ID needed).
3. **MDLP ships embedded (zero-infra) + a one-command scale.** The app bundles the embedded
   tier so it opens with no setup, plus `mdlp/setup-stores.sh` to **scale the `truth` store
   to a native Homebrew PostgreSQL** when you want a real database (Postgres bundled driver;
   other roles stay embedded). The heavy DBs themselves can't be *bundled* (size + licensing)
   — brew installs them on the user's machine; the app then uses them via `~/.turing-agents/mdlp.toml`.

> Building the `.app` runs on **your** Mac (`build.sh` needs py2app + a GUI); it can't be
> produced/verified in a headless/CI-less session. The app code itself is unit-tested
> (`tests/test_desktop.py`) and is bundle-aware (`_app_core()` resolves resources from
> inside the `.app`).

## Known fast-follows (not in the MVP)

- **Per-launch auth token.** `serve.py` binds `127.0.0.1` with no auth — fine for a single
  user, but a packaged app should require a per-launch token so other local processes can't
  drive the board. The clean shim: `serve.py` takes an optional token; the app loads
  `…/?token=XYZ`, the server sets an auth cookie, and `dashboard.html` stays untouched. Done
  as an **additive** change to `serve.py` (the browser path stays open by default).
- **Native menubar/tray + notifications** (curator digests, task→Review), launch-at-login,
  deep links — the `mac-native-integrator` role.

## Files

| File | What |
|---|---|
| `turing_app.py` | the app: in-process `serve.py` + pywebview window (`start_server`, `main`) |
| `__main__.py` | `python -m desktop` entry |
| `setup_py2app.py` | optional py2app bundler for a local `.app` |
| `requirements.txt` | `pywebview` |
| `../tests/test_desktop.py` | verifies the in-process server serves the live dashboard |
