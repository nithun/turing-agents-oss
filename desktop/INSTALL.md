# Turing Agents — build the Mac app & set it up on a new laptop

Step-by-step: build `Turing Agents.app`, move it to another Mac, and run it.

> **What the app is:** a native window = the full dashboard + control plane + MDLP
> analytics, self-contained (its own Python, no Docker). **What it needs:** to actually
> *run/evolve agents* it calls **Claude Code** (`claude`), which you install once on the
> machine — the app is the cockpit; Claude Code is the engine.

---

## 0. Before you start

**The code:** everything is on branch `desktop-mac`. Get it onto the build machine by either
pushing it to GitHub and cloning, or copying the repo folder over.

**Build machine prereqs (a Mac):** Python 3.10+, the Xcode Command Line Tools
(`xcode-select --install`). The build script installs the Python deps itself.

---

## 1. Build the app (on a Mac that has the code)

```bash
cd turing-agents
git checkout desktop-mac

python3 -m venv .venv && source .venv/bin/activate

bash desktop/build.sh
```

`build.sh` installs `py2app` + `pywebview` + `mdlp[postgres]`, bundles the engine + dashboard
+ framework + MDLP (embedded), and produces:

- **`dist/Turing Agents.app`** — the double-click app
- **`dist/Turing-Agents.dmg`** — a disk image to hand to someone else

> First py2app build on a machine can take a few minutes. If it errors on a missing module,
> re-run after `pip install <module>` — bundling pure-Python apps occasionally needs a nudge.

---

## 2. Put it on the new laptop

Copy **`Turing Agents.app`** (or the `.dmg`) over — AirDrop, USB, or attach it to a GitHub
release. Then on the new laptop:

- **Self-use (unsigned):** right-click `Turing Agents.app` → **Open** → **Open** (this one-time
  step trusts an unsigned app), then drag it to **`/Applications`**.
- **Distribute cleanly (no warning on other Macs):** sign + notarize it first (needs an Apple
  Developer ID — see the commands `build.sh` prints, or `desktop/README.md`).

---

## 3. New-laptop one-time setup (for full features)

1. **Claude Code** — install it and log in (`claude login`). Needed to run/evolve agents and
   the MDLP live runner. *(Without it, the dashboard, board, project management, and MDLP
   competence-from-logs all still work — you just can't execute agents.)*
2. *(Optional) MDLP on a real database* — the app runs MDLP on the embedded tier (zero infra)
   by default. To scale the canonical store to native PostgreSQL, see the appendix.

---

## 4. Run it & add your first project

1. Open **Turing Agents** from `/Applications` → a native window opens on the dashboard.
2. **Projects** → **+ Add project** → **Browse…** (native folder picker) → pick a project
   folder → **Add**.
   - Folder already has the framework → it's registered instantly.
   - Plain folder → choose **"Initialize framework here"** to graft the framework in (clean
     memory) and register it.
3. Open that folder in **Claude Code / Cowork** and start working. The board, agents, and
   competence update live in the window.

That's the loop: **install the app once · add a project · work in Claude Code · watch it on the
dashboard.**

---

## Appendix A — Run from source (skip building a `.app`)

Fastest way to try it on the new laptop without packaging:

```bash
git clone <your-repo-url> turing-agents && cd turing-agents
git checkout desktop-mac
python3 -m venv .venv && source .venv/bin/activate
pip install -e ./mdlp -r desktop/requirements.txt
python -m desktop          # opens the same native window
```

## Appendix B — Scale MDLP to native PostgreSQL (Homebrew)

Embedded is the default (zero infra). To put the canonical `truth` store on a real DB:

```bash
bash mdlp/setup-stores.sh        # brew-installs + starts Postgres, writes ~/.turing-agents/mdlp.toml
python -m mdlp.cli link <project> --report   # now uses Postgres for truth, embedded for the rest
```

## Appendix C — Help improve the algorithm (optional, privacy-first)

```bash
python -m mdlp.cli bench         # algorithm metrics on a synthetic corpus — NO project data
```
Share the output via the GitHub issue link it prints. Nothing is ever sent automatically.
