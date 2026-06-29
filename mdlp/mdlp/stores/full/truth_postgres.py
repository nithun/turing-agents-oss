"""PostgreSQL adapter for the MDLP TruthStore (cold, append-only source of truth).

Implements ``mdlp.stores.ports.TruthStore`` on top of PostgreSQL via **psycopg
(psycopg3)**. The canonical event log, eval results, and checkpoint lineage live in
three tables created idempotently at construction time. Every other store in the
hybrid architecture is a projection of what is written here, so this backend is
deliberately simple and durable: plain inserts, JSONB for the variable-shaped
payloads, and ordered reads.

``psycopg`` is imported at module top level so that a missing dependency fails loudly
with ``ImportError`` the moment this module is imported, rather than at first use.

Wire it via config, e.g. ``truth = "postgresql://user:pass@host/mdlp"``.
"""
from __future__ import annotations

from typing import Iterator, Optional

import psycopg
from psycopg.types.json import Jsonb

from ..config import RoleConfig
from ..schemas import Event, EvalResult, Lineage

# --- DDL (idempotent) -------------------------------------------------------

_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS events (
        id      TEXT PRIMARY KEY,
        ts      DOUBLE PRECISION NOT NULL,
        type    TEXT NOT NULL,
        payload JSONB NOT NULL,
        actor   TEXT NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS events_type_ts_idx ON events (type, ts)",
    """
    CREATE TABLE IF NOT EXISTS evals (
        id            TEXT PRIMARY KEY,
        ts            DOUBLE PRECISION NOT NULL,
        skill         TEXT NOT NULL,
        difficulty    TEXT NOT NULL,
        split         TEXT NOT NULL,
        n_pass        INTEGER NOT NULL,
        n_total       INTEGER NOT NULL,
        verifier      TEXT NOT NULL,
        item_ids      JSONB NOT NULL,
        checkpoint_id TEXT
    )
    """,
    "CREATE INDEX IF NOT EXISTS evals_skill_split_idx ON evals (skill, split)",
    """
    CREATE TABLE IF NOT EXISTS lineage (
        checkpoint_id TEXT PRIMARY KEY,
        parent        TEXT,
        dataset_id    TEXT,
        eval_run_id   TEXT
    )
    """,
)


class PostgresTruthStore:
    """Append-only canonical truth log backed by PostgreSQL.

    Holds a single persistent autocommit connection for the lifetime of the store;
    each method runs its statements on that connection. Call :meth:`close` to release
    it.
    """

    def __init__(self, cfg: RoleConfig) -> None:
        """Connect using ``cfg.dsn`` (a ``postgresql://...`` URL) and create tables.

        The connection is opened in autocommit mode so that each append/read is a
        self-contained statement, and the schema is created idempotently so a fresh
        database and an existing one are both valid starting points.
        """
        # bounded connect: a HUNG host (firewall black-hole) must not block — the auto-ingest
        # learn step runs backgrounded every turn and would otherwise leak stuck processes.
        self._conn = psycopg.connect(cfg.dsn, autocommit=True, connect_timeout=5)
        with self._conn.cursor() as cur:
            for stmt in _SCHEMA:
                cur.execute(stmt)

    # --- writes -------------------------------------------------------------

    def append_event(self, ev: Event) -> str:
        """Append one event to the canonical log and return its id."""
        with self._conn.cursor() as cur:
            # idempotent (last-write-wins) to match the embedded SQLite store's
            # `INSERT OR REPLACE` — re-ingesting the same project must not crash.
            cur.execute(
                "INSERT INTO events (id, ts, type, payload, actor) "
                "VALUES (%s, %s, %s, %s, %s) "
                "ON CONFLICT (id) DO UPDATE SET "
                "ts = EXCLUDED.ts, type = EXCLUDED.type, "
                "payload = EXCLUDED.payload, actor = EXCLUDED.actor",
                (ev.id, ev.ts, ev.type, Jsonb(ev.payload), ev.actor),
            )
        return ev.id

    def record_eval(self, r: EvalResult, lineage: Optional[Lineage] = None) -> str:
        """Insert an eval result and, if provided, upsert its lineage row; return ``r.id``.

        Lineage is upserted (insert-or-update on ``checkpoint_id``) so re-recording a
        checkpoint's provenance is idempotent and last-write-wins.
        """
        with self._conn.cursor() as cur:
            # idempotent (last-write-wins), matching embedded `INSERT OR REPLACE`.
            cur.execute(
                "INSERT INTO evals "
                "(id, ts, skill, difficulty, split, n_pass, n_total, verifier, item_ids, checkpoint_id) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
                "ON CONFLICT (id) DO UPDATE SET "
                "ts = EXCLUDED.ts, skill = EXCLUDED.skill, difficulty = EXCLUDED.difficulty, "
                "split = EXCLUDED.split, n_pass = EXCLUDED.n_pass, n_total = EXCLUDED.n_total, "
                "verifier = EXCLUDED.verifier, item_ids = EXCLUDED.item_ids, "
                "checkpoint_id = EXCLUDED.checkpoint_id",
                (
                    r.id,
                    r.ts,
                    r.skill,
                    r.difficulty,
                    r.split,
                    r.n_pass,
                    r.n_total,
                    r.verifier,
                    Jsonb(r.item_ids),
                    r.checkpoint_id,
                ),
            )
            if lineage is not None:
                cur.execute(
                    "INSERT INTO lineage (checkpoint_id, parent, dataset_id, eval_run_id) "
                    "VALUES (%s, %s, %s, %s) "
                    "ON CONFLICT (checkpoint_id) DO UPDATE SET "
                    "parent = EXCLUDED.parent, "
                    "dataset_id = EXCLUDED.dataset_id, "
                    "eval_run_id = EXCLUDED.eval_run_id",
                    (
                        lineage.checkpoint_id,
                        lineage.parent,
                        lineage.dataset_id,
                        lineage.eval_run_id,
                    ),
                )
        return r.id

    # --- reads --------------------------------------------------------------

    def read_events(
        self, *, type: Optional[str] = None, since: Optional[float] = None
    ) -> Iterator[Event]:
        """Yield events ordered by ``ts``, optionally filtered by type and/or start time.

        ``since`` is inclusive (``ts >= since``).
        """
        sql = "SELECT id, ts, type, payload, actor FROM events"
        clauses: list[str] = []
        params: list[object] = []
        if type is not None:
            clauses.append("type = %s")
            params.append(type)
        if since is not None:
            clauses.append("ts >= %s")
            params.append(since)
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY ts"

        with self._conn.cursor() as cur:
            cur.execute(sql, params)
            for row in cur:
                yield Event(
                    id=row[0],
                    ts=row[1],
                    type=row[2],
                    payload=row[3] or {},
                    actor=row[4],
                )

    def read_evals(
        self, *, skill: Optional[str] = None, split: Optional[str] = None
    ) -> Iterator[EvalResult]:
        """Yield eval results ordered by ``ts``, optionally filtered by skill and/or split."""
        sql = (
            "SELECT id, ts, skill, difficulty, split, n_pass, n_total, "
            "verifier, item_ids, checkpoint_id FROM evals"
        )
        clauses: list[str] = []
        params: list[object] = []
        if skill is not None:
            clauses.append("skill = %s")
            params.append(skill)
        if split is not None:
            clauses.append("split = %s")
            params.append(split)
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY ts"

        with self._conn.cursor() as cur:
            cur.execute(sql, params)
            for row in cur:
                yield EvalResult(
                    id=row[0],
                    ts=row[1],
                    skill=row[2],
                    difficulty=row[3],
                    split=row[4],
                    n_pass=row[5],
                    n_total=row[6],
                    verifier=row[7],
                    item_ids=row[8] or [],
                    checkpoint_id=row[9],
                )

    def lineage(self, checkpoint_id: str) -> Optional[Lineage]:
        """Return the lineage row for ``checkpoint_id``, or ``None`` if unrecorded."""
        with self._conn.cursor() as cur:
            cur.execute(
                "SELECT checkpoint_id, parent, dataset_id, eval_run_id "
                "FROM lineage WHERE checkpoint_id = %s",
                (checkpoint_id,),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return Lineage(
            checkpoint_id=row[0],
            parent=row[1],
            dataset_id=row[2],
            eval_run_id=row[3],
        )

    # --- lifecycle ----------------------------------------------------------

    def close(self) -> None:
        """Close the underlying connection. Safe to call more than once."""
        if self._conn is not None and not self._conn.closed:
            self._conn.close()
