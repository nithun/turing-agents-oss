# mdlp — Multi-Dimensional Learning Pathways

The opt-in **Layer 3** of turing-agents: a self-learning loop for agents over a
pluggable hybrid datastore, **linked to every Turing agent**. It has its own
dependencies and is **never imported by the pure-stdlib `app/` control plane** — the
bridge is one-directional (MDLP reads the framework's `.claude/` files; the framework
never imports MDLP).

Design: [`../docs/mdlp/design/ALGORITHM-v0.2-pathway-learner.md`](../docs/mdlp/design/ALGORITHM-v0.2-pathway-learner.md) ·
data layer: [`../docs/mdlp/DATA-LAYER.md`](../docs/mdlp/DATA-LAYER.md) ·
the agent link: [`../docs/mdlp/LINKAGE.md`](../docs/mdlp/LINKAGE.md).

## Store tier — two tiers, embedded by default

The algorithm depends only on the **ports** (`mdlp/stores/ports.py`), so the substrate is
swappable by config — pick **embedded** (zero-infra, the default floor) or the **full
5-store** tier per role, by DSN, only when real transition data justifies the heavier
backend (the L-010 evidence gate). The truth store is canonical; the rest are rebuildable
projections (`mdlp/stores/rebuild.py`).

| Role | Embedded tier (default, zero-infra) | Full tier (opt-in, scale) |
|---|---|---|
| `TruthStore` (canonical log) | **SQLite** (stdlib) | PostgreSQL |
| `StateStore` (competence field) | **SQLite + JSON** | MongoDB |
| `VectorStore` (recall/clustering) | **in-proc cosine** | Qdrant |
| `GraphStore` (pathway graph) | **in-proc DiGraph** | Neo4j |
| `CacheStore` (hot layer) | **in-proc dict + TTL** | Redis |
| `ArtifactStore` (checkpoints) | **local FS + JSON** | S3 / MinIO |

Adopt a heavy backend one role at a time — a service on `127.0.0.1` is identical to the
app whether **Homebrew** or **Docker** (`docker-compose.yml`) started it. Provisioning ≠
connecting; the app never *requires* a database to run.

## The learning spine (store-independent, unit-tested)

| Module | Role |
|---|---|
| `state.py` | dual Beta posteriors, `n_min` floor, `significant()`, learning-progress-as-slope |
| `eval.py` | verifier (output ∧ shape ∧ counterfactual), held-out/public split, reliability admission |
| `memory.py` | SkillLibrary — held-out-clean retrieval + counterfactual credit |
| `decision.py` | learning-gain π — Thompson over LP, coverage floor, hard cost |
| `loop.py` | composite commit/rollback gate + circuit breaker |
| `domain.py` | a deterministic synthetic domain that proves the learning claim offline |

## The agent link (`mdlp/adapters/`)

Links **every current and future Turing agent** to MDLP:

```bash
python -m mdlp.cli agents .                  # every linkable agent (.claude/agents/*.md)
python -m mdlp.cli link . --report           # ingest the logs, print per-agent competence
```

- `discover_agents(root)` — all agents under `.claude/agents/*.md` (globbed each call, so a
  **new agent links automatically**; the StateStore is schemaless).
- `ingest(root, stores)` — projects `.claude/memory/{interactions,audit,evolution-log}.jsonl`
  into the TruthStore; board transitions **and** the product-strategy squad's
  `outcome`/`confidence` records become per-agent evals (the ≥80 confidence gate = pass).
- `project_competence` / `link_project` — per-agent competence via `rebuild_state`.
- `AgentLearningLoop` + verifiers — `BoardOutcomeVerifier` is the **public** production
  signal (descriptive, gameable); `LiveRunnerVerifier(runner, check)` is the **held-out**,
  gamed-proof signal (`runner.py`: `ClaudeRunner` runs the agent via `claude` headless —
  gated at runtime; `FakeRunner` proves the path hermetically).

## Install & run

```bash
pip install -e .                              # embedded tier — ZERO infra, runs out of the box
python -m mdlp.cli link /path/to/project --report
```

### Scale a role to a native service (Homebrew)

The embedded tier is the floor; promote a role to a real database when it's justified. The
default scale is the canonical **`truth` store → PostgreSQL via Homebrew** (the license-safe
choice). One command installs + starts it and writes the config:

```bash
bash mdlp/setup-stores.sh                     # truth -> brew PostgreSQL; every other role stays embedded
bash mdlp/setup-stores.sh all                 # the full 5-store hybrid (Postgres/Mongo/Qdrant/Neo4j/Redis)
bash mdlp/setup-stores.sh --dry-run all       # print what it would install, change nothing
python -m mdlp.cli stores --status            # per-role: embedded / installed / running, + DSN
python -m mdlp.cli link /path/to/project --report   # now uses the scaled roles, embedded for the rest
```

`setup-stores.sh` writes `~/.turing-agents/mdlp.toml`; `StoresConfig.load()` reads it
(precedence: `mdlp.toml` → `MDLP_STORE_*` env → embedded). Scale selected roles: `bash
mdlp/setup-stores.sh truth cache`, or point any role at a DSN in `mdlp.toml`. The **desktop
app installs the missing 5 automatically on launch** and exposes a **Stores** view to enter
connection details for instances you already run (see `desktop/README.md`). Prefer
containers? `docker compose up -d` instead — a service on `127.0.0.1` is identical to MDLP
whichever started it.

> The `truth` PostgreSQL adapter is contract-tested; verify it against your live brew
> Postgres with `MDLP_STORE_TRUTH=postgresql://localhost/mdlp MDLP_INTEGRATION=1 pytest tests/integration`.

## Tests

```bash
PYTHONPATH=. pytest                            # spine + embedded + adapter logic (hermetic, no DB/API)
docker compose up -d && MDLP_INTEGRATION=1 pytest tests/integration       # the full tier (live)
MDLP_LIVE_RUNNER=1 pytest tests/integration/test_live_runner.py           # the real claude runner
```

## Help improve the algorithm (privacy-first)

```bash
python -m mdlp.cli bench        # algorithm metrics on the SYNTHETIC corpus — no project data
```

`mdlp bench` measures the *algorithm*, not your project: the held-out learning margin,
competence calibration, and whether the red-team gate defenses fire — on a deterministic
synthetic domain that contains **no paths, no agent names, no project content** (enforced by
a test). Share the output via the GitHub issue form it links to, and the gates/priors can be
tuned across machines — **your project never leaves your machine.** (No telemetry is ever
sent automatically; sharing is a manual, opt-in paste.)

## Status & gates

- **Done:** two-tier store layer (embedded default + full opt-in); the B1–B7 learning spine
  (unit-tested); the agent↔MDLP link (every agent discovered + competence-projected from
  real outcomes); the live runner wired (path proven with `FakeRunner`).
- **Gated:** the real `claude` run (`MDLP_LIVE_RUNNER=1`); trusting weak model-as-judge
  checks needs a reliability audit ≥ ρ_min (C0); the full tier's live integration
  (`MDLP_INTEGRATION=1`); **M1** growth schema; **M2** GPU weight axis.
