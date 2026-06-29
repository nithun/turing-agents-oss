# CI workflow (staged here pending `workflow` scope)

`github-actions-test.yml` is the GitHub Actions workflow that runs the test suites on every push/PR (Python 3.10–3.12). It lives here, **not** in `.github/workflows/`, because the current `gh` token lacks the `workflow` OAuth scope — GitHub rejects any push that creates or modifies a file under `.github/workflows/`.

## What it covers

On each Python version in the 3.10–3.12 matrix, the workflow:

1. **App suite + coverage** — `python -m pytest --cov=turing_core --cov=turing_mcp --cov-report=term-missing --cov-fail-under=87` (the stdlib control plane). Coverage is measured on the control-plane core only; the default invocation also collects the e2e/desktop suites (they run, but contribute no measured coverage by design). `--cov-fail-under=87` gates the floor the top-level README advertises.
2. **mdlp suite** — `pip install -e ./mdlp` then `cd mdlp && python -m pytest -q` (the memory/data-layer package).
3. **Dashboard JS syntax check** — extracts the single inline `<script>` block from `app/core/dashboard.html`, swaps the `/*__MODEL__*/null` injection point for `({})`, and runs `node --check` on it (the extracted JS goes to a temp dir, never the repo). This catches a broken dashboard before it ships, without a browser. The step asserts there is **exactly one** `<script>` block and uses a non-greedy capture, so adding a second inline script later fails loudly rather than silently checking a concatenated span.

## Enable CI (one time)

To turn CI on, move the workflow into `.github/workflows/` and push from a token/login that **has** the `workflow` OAuth scope (the current one lacks it, which is why the file lives in `ci/`):

```bash
gh auth refresh -h github.com -s workflow      # grants the workflow scope (interactive)
mkdir -p .github/workflows
git mv ci/github-actions-test.yml .github/workflows/test.yml
git commit -m "ci: enable tests workflow"
git push                                        # must be a token/login WITH the workflow scope
```

Once it lands, the `tests` badge in the top-level README goes live. Until then the suites still run locally via `scripts/test.sh` (and `cd mdlp && pytest -q`).
