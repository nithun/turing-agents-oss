"""Redis adapter for the MDLP CacheStore — the hot "act fast" layer.

Role in the act/learn loop
--------------------------
MDLP runs a tight perception→act→learn loop. The *act* half must be fast: on every
step the policy reads the materialized frontier (which skills are unlocked next), the
current state vector, and hot competence projections, then chooses what to attempt.
Those reads happen far more often than they change, so they live in Redis — a hot,
in-memory cache — rather than being recomputed from the cold TruthStore or the warm
StateStore each time. Everything here is a *projection*: a short-lived, rebuildable
view of canonical state. If the cache is cold or wrong, the system is still correct
(it just re-derives from TruthStore/StateStore); the cache only makes it fast. Hence
values are written with a TTL by default and treated as disposable.

Why checkpoint-versioned invalidation matters
----------------------------------------------
The *learn* half periodically produces a new model checkpoint (the parameter axis
advances). The moment a new checkpoint is registered, every cached projection that was
computed against the OLD checkpoint is stale: the frontier the old model could reach,
its competence estimates, its state vectors — all describe a model that no longer
exists. Acting on that stale competence after a model change is a real correctness/
quality hazard: the policy would plan over a frontier the current model has already
outgrown (or can no longer support), wasting steps and corrupting the learning signal.

A blanket cache flush on every checkpoint would also evict still-valid, checkpoint-
independent entries and stampede the cold stores. So instead we *version* cache entries
by the checkpoint that produced them. When a projection is written via
``set_versioned(key, value, checkpoint_id, ...)`` we register the key under a Redis SET
``"<prefix>ckpt:<checkpoint_id>"``. When that checkpoint is superseded, ``invalidate``
deletes exactly the keys stamped with it (and the tracking set), leaving unrelated
entries intact. Plain ``set`` (no checkpoint) is for genuinely checkpoint-agnostic data
that need not be invalidated on a model change.

Backend: redis-py (``import redis``). A missing dependency surfaces as an ImportError
at import time, by design — the full tier requires the real driver.
"""
from __future__ import annotations

import json
from typing import Any, Optional

import redis

from ..config import RoleConfig


class RedisCacheStore:
    """CacheStore backed by Redis (implements ``mdlp.stores.ports.CacheStore``).

    Connection comes from ``cfg.dsn`` (``redis://host:port/db``). All keys — both
    payload keys and the per-checkpoint tracking sets — are namespaced under
    ``cfg.options["prefix"]`` (default ``"mdlp:"``) so the cache can share a Redis
    instance with other tenants. ``cfg.options["default_ttl"]`` (seconds), if set,
    is applied to every write that doesn't pass an explicit ``ttl`` — keeping these
    hot projections short-lived and self-expiring.
    """

    def __init__(self, cfg: RoleConfig) -> None:
        self._cfg = cfg
        self._prefix: str = cfg.options.get("prefix", "mdlp:")
        # default_ttl is optional; None means "no implicit expiry".
        dt = cfg.options.get("default_ttl")
        self._default_ttl: Optional[int] = int(dt) if dt is not None else None
        # decode_responses=True so we work with str payloads (JSON) rather than bytes.
        self._r = redis.Redis.from_url(cfg.dsn, decode_responses=True)

    # -- key helpers ------------------------------------------------------------

    def _k(self, key: str) -> str:
        """Namespace a payload key with the configured prefix."""
        return f"{self._prefix}{key}"

    def _ckpt_key(self, checkpoint_id: str) -> str:
        """The tracking SET that records which keys belong to ``checkpoint_id``."""
        return f"{self._prefix}ckpt:{checkpoint_id}"

    def _resolve_ttl(self, ttl: Optional[int]) -> Optional[int]:
        """Explicit ttl wins; otherwise fall back to the configured default (if any)."""
        return ttl if ttl is not None else self._default_ttl

    # -- CacheStore protocol ----------------------------------------------------

    def get(self, key: str) -> Any:
        """Return the JSON-deserialized value for ``key``, or ``None`` if missing."""
        raw = self._r.get(self._k(key))
        if raw is None:
            return None
        return json.loads(raw)

    def set(self, key: str, value: Any, *, ttl: Optional[int] = None) -> None:
        """JSON-serialize ``value`` and store it under ``key``.

        ``ttl`` (seconds) bounds the entry's lifetime; when omitted, the configured
        ``default_ttl`` is used if present, otherwise the entry has no expiry. Use
        this for checkpoint-agnostic data; for checkpoint-versioned projections that
        must be droppable on a model change, use :meth:`set_versioned`.
        """
        payload = json.dumps(value)
        effective_ttl = self._resolve_ttl(ttl)
        # ex=None is a valid no-expiry call for redis-py.
        self._r.set(self._k(key), payload, ex=effective_ttl)

    def set_versioned(
        self,
        key: str,
        value: Any,
        checkpoint_id: str,
        *,
        ttl: Optional[int] = None,
    ) -> None:
        """Store a projection AND register it under ``checkpoint_id`` for invalidation.

        Writes the value exactly like :meth:`set`, then adds the (namespaced) key to
        the Redis SET ``"<prefix>ckpt:<checkpoint_id>"``. A later
        ``invalidate(checkpoint_id)`` will delete every key tracked there. The tracking
        set is given a TTL too (the entry's effective TTL plus a small grace margin) so
        an orphaned tracking set self-cleans even if ``invalidate`` is never called.
        Done in a pipeline so the value and its registration land atomically.
        """
        payload = json.dumps(value)
        effective_ttl = self._resolve_ttl(ttl)
        full_key = self._k(key)
        ckpt_key = self._ckpt_key(checkpoint_id)

        pipe = self._r.pipeline()
        pipe.set(full_key, payload, ex=effective_ttl)
        pipe.sadd(ckpt_key, full_key)
        if effective_ttl is not None:
            # Keep the tracking set alive at least as long as its longest-lived member,
            # with a grace margin, so it never expires out from under a live entry.
            pipe.expire(ckpt_key, effective_ttl + 60)
        pipe.execute()

    def delete(self, key: str) -> None:
        """Delete a single cached entry (no-op if it doesn't exist)."""
        self._r.delete(self._k(key))

    def invalidate(self, checkpoint_id: str) -> None:
        """Drop every cache entry stamped with a SUPERSEDED checkpoint.

        Reads the tracking SET ``"<prefix>ckpt:<checkpoint_id>"``, deletes all keys it
        references, then deletes the tracking set itself. Called when a new checkpoint
        is registered so the policy never acts on competence/frontier projections that
        belonged to a now-replaced model. No-op if the checkpoint was never tracked.
        """
        ckpt_key = self._ckpt_key(checkpoint_id)
        members = self._r.smembers(ckpt_key)
        pipe = self._r.pipeline()
        if members:
            # members are already fully-prefixed keys (registered via set_versioned).
            pipe.delete(*members)
        pipe.delete(ckpt_key)
        pipe.execute()

    def flush_all(self) -> None:
        """Drop every key under this role's prefix — values AND the ``ckpt:`` tracking sets.

        Scoped to ``self._prefix`` rather than ``FLUSHDB``: the Redis instance may be shared,
        and a cache role has no business clearing anyone else's keys. This exists because
        ``invalidate()`` is a documented no-op for an unregistered checkpoint id, so it could
        never serve as the post-rebuild signal on this tier.
        """
        batch: list[str] = []
        for key in self._r.scan_iter(match=f"{self._prefix}*"):
            batch.append(key)
            if len(batch) >= 500:
                self._r.delete(*batch)
                batch = []
        if batch:
            self._r.delete(*batch)

    def close(self) -> None:
        """Release the Redis connection pool."""
        self._r.close()
