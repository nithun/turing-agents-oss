"""MongoDB adapter for the MDLP StateStore (warm, the growing competence field).

Implements ``mdlp.stores.ports.StateStore`` on top of MongoDB via **pymongo**. The
state layer holds the dual competence posterior — a Beta(mastery) and a Beta(drift)
per ``(skill, difficulty[, context])`` cell — and that field *grows*: as the system
discovers new skills, new difficulty bands, and new contexts from data, fresh cells
simply appear. A schemaless document store is the right home for this precisely
because the set of cells (and, over time, the shape of what a cell carries) is open
and emergent rather than fixed up front. A relational schema would force a migration
every time the competence field sprouts a new dimension; here a new cell is just a
new document. Each document is self-describing, indexed by its natural key, and can
gain optional fields without touching the ones already written — so the store can
expand alongside the learner with no DDL and no downtime.

``pymongo`` is imported at module top level so that a missing dependency fails loudly
with ``ImportError`` the moment this module is imported, rather than at first use.

Wire it via config, e.g. ``state = "mongodb://host:27017/mdlp"``.
"""
from __future__ import annotations

from typing import Iterator, Optional

import pymongo

from ..config import RoleConfig
from ..schemas import Beta, Cell


class MongoStateStore:
    """The growing competence field backed by MongoDB.

    Holds a single :class:`pymongo.MongoClient` for the lifetime of the store. Cells
    live in one collection (default ``competence_cells``) keyed uniquely by
    ``(skill, difficulty, context)``; :meth:`snapshot` copies the live cells into a
    sibling ``snapshots`` collection tagged with a checkpoint id. Call :meth:`close`
    to release the client.
    """

    def __init__(self, cfg: RoleConfig) -> None:
        """Connect using ``cfg.dsn`` and ensure the collections and index exist.

        ``cfg.dsn`` is a ``mongodb://host:port/dbname`` URL; the database is taken
        from the URL path (defaulting to ``mdlp`` when the path is empty). The cell
        collection name defaults to ``competence_cells`` and can be overridden via
        ``cfg.options["collection"]``. A unique index on the natural key
        ``(skill, difficulty, context)`` is created idempotently so that
        :meth:`put` can upsert by key and duplicate cells are impossible.
        """
        self._client = pymongo.MongoClient(cfg.dsn)

        db_name = self._client.get_default_database().name if _has_default_db(cfg.dsn) else "mdlp"
        self._db = self._client[db_name]

        coll_name = cfg.options.get("collection", "competence_cells")
        self._cells = self._db[coll_name]
        self._snapshots = self._db["snapshots"]

        # Unique natural key. ``context`` is stored as "" (never null) when absent so
        # the unique index treats "no context" as a single, well-defined value.
        self._cells.create_index(
            [
                ("skill", pymongo.ASCENDING),
                ("difficulty", pymongo.ASCENDING),
                ("context", pymongo.ASCENDING),
            ],
            unique=True,
            name="cell_key",
        )
        # Snapshots are looked up by checkpoint; index that lookup path.
        self._snapshots.create_index(
            [("checkpoint_id", pymongo.ASCENDING)],
            name="snapshot_checkpoint",
        )

    # --- read ---------------------------------------------------------------

    def get(self, skill: str, difficulty: str, context: Optional[str] = None) -> Optional[Cell]:
        """Return the cell for ``(skill, difficulty, context)``, or ``None`` if absent.

        ``context`` of ``None`` matches the cell stored without a context (``""`` on
        disk); reconstruction maps that empty string back to ``None``.
        """
        doc = self._cells.find_one(
            {"skill": skill, "difficulty": difficulty, "context": context or ""}
        )
        return _doc_to_cell(doc) if doc is not None else None

    def cells(self, *, skill: Optional[str] = None) -> Iterator[Cell]:
        """Yield every cell, optionally filtered to a single ``skill``.

        Reconstructs a :class:`Cell` (with both Beta posteriors) from each document.
        """
        query: dict[str, object] = {} if skill is None else {"skill": skill}
        for doc in self._cells.find(query):
            yield _doc_to_cell(doc)

    # --- write --------------------------------------------------------------

    def put(self, cell: Cell) -> None:
        """Upsert ``cell`` by its natural key ``(skill, difficulty, context)``.

        The whole document is replaced, so re-putting a cell is idempotent and is the
        canonical way a posterior update lands in the state layer.
        """
        ctx = cell.context or ""
        self._cells.replace_one(
            {"skill": cell.skill, "difficulty": cell.difficulty, "context": ctx},
            _cell_to_doc(cell),
            upsert=True,
        )

    def snapshot(self, checkpoint_id: str) -> None:
        """Copy the current cells into the ``snapshots`` collection under ``checkpoint_id``.

        Each live cell document is re-stamped with ``checkpoint_id`` and inserted as a
        fresh snapshot document (its own ``_id``), so the snapshot is an immutable
        point-in-time copy of the whole field and does not collide with the live key
        index. Re-snapshotting the same ``checkpoint_id`` is made idempotent by first
        clearing any existing snapshot rows for that checkpoint.
        """
        self._snapshots.delete_many({"checkpoint_id": checkpoint_id})
        batch = []
        for doc in self._cells.find({}):
            doc.pop("_id", None)
            doc["checkpoint_id"] = checkpoint_id
            batch.append(doc)
        if batch:
            self._snapshots.insert_many(batch)

    # --- lifecycle ----------------------------------------------------------

    def close(self) -> None:
        """Close the underlying client. Safe to call more than once."""
        if self._client is not None:
            self._client.close()


# --- document <-> Cell mapping ----------------------------------------------


def _has_default_db(dsn: str) -> bool:
    """True when the ``mongodb://`` URL carries a non-empty database path component."""
    tail = dsn.split("://", 1)[-1]
    path = tail.split("/", 1)[1] if "/" in tail else ""
    path = path.split("?", 1)[0]  # strip any query string (e.g. ?authSource=admin)
    return bool(path)


def _cell_to_doc(cell: Cell) -> dict[str, object]:
    """Serialize a :class:`Cell` into its schemaless Mongo document."""
    return {
        "skill": cell.skill,
        "difficulty": cell.difficulty,
        "context": cell.context or "",
        "mastery": cell.mastery.as_dict(),
        "drift": cell.drift.as_dict(),
        "n_eff": cell.n_eff,
        "updated_ts": cell.updated_ts,
        "checkpoint_id": cell.checkpoint_id,
    }


def _doc_to_cell(doc: dict) -> Cell:
    """Reconstruct a :class:`Cell` from a Mongo document.

    The stored empty-string ``context`` is mapped back to ``None`` so that callers see
    the same value they passed in.
    """
    ctx = doc.get("context") or ""
    return Cell(
        skill=doc["skill"],
        difficulty=doc["difficulty"],
        mastery=Beta.from_dict(doc["mastery"]),
        drift=Beta.from_dict(doc["drift"]),
        context=ctx or None,
        n_eff=float(doc.get("n_eff", 0.0)),
        updated_ts=float(doc.get("updated_ts", 0.0)),
        checkpoint_id=doc.get("checkpoint_id"),
    )
