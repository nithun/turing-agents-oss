# Tests

The Turing Agents test suite. **Framework: `pytest`** (not a home-grown one — building a test framework is wasted effort; even Frappe's `FrappeTestCase` is just `unittest` + helpers). We mirror that idea: pytest as the runner, plus a thin **factory** layer in `conftest.py` (the genuinely useful "Frappe-like" part).

## Run

```bash
# one-time dev setup
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt

# run
scripts/test.sh            # all tests
scripts/test.sh --cov      # with coverage
scripts/test.sh -k conduct # filter
```

CI runs the same on every push/PR (`.github/workflows/test.yml`, Python 3.10–3.12).

> The shipped product (`app/`) stays **pure standard library** — pytest is a *dev/test* dependency only, never a runtime one.

## Layout

| File | Covers |
|---|---|
| `conftest.py` | fixtures + factories: `turing_home` (isolated control-plane home), `make_project` (throwaway Turing repo), `run_cli` (subprocess CLI) |
| `test_core.py` | registry, status parsing, board counting, pause/resume, dashboard, the **conductor** (status-only, evolve-on-activity, paused-skip, fleet kill-switch) |
| `test_mcp.py` | MCP protocol (initialize / tools/list / tools/call / notifications / errors) + every tool |
| `test_cli.py` | the real `turing` CLI end-to-end via subprocess |
| `test_scripts.py` | bash guards (fleet `DISABLED`, evolve recursion guard, safe `--remove`) |

## Writing a test

Use the factories — don't hand-roll a project:

```python
def test_something(turing_home, make_project):
    p = make_project(profiled=False, backlog=2, blocked=1)
    turing_core.register(p["path"])
    ...
```

Every test is hermetic: `turing_home` repoints the control-plane paths to a temp dir, and `make_project` builds a valid throwaway repo. No test touches your real `~/.turing-agents` or any real project. The `evolve.sh` stub a factory writes just touches a marker file — tests never invoke `claude`.
