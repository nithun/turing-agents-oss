"""S3 / MinIO adapter for the MDLP ArtifactStore (checkpoints + datasets + registry).

Implements ``mdlp.stores.ports.ArtifactStore`` on top of any S3-compatible object
store (AWS S3 or a self-hosted MinIO) via **boto3**. This is the cold "parameter axis"
backend (M2): it holds the actual model checkpoint blobs, the training datasets that
produced them, and a small JSON model registry of :class:`CheckpointMeta` entries used
for promotion (``probation`` -> ``merged``) and garbage collection.

Object layout under the single bucket parsed from ``cfg.dsn`` (``s3://bucket``):

    checkpoints/<ckpt_id>        the raw checkpoint bytes
    datasets/<dataset_id>        the raw dataset bytes
    registry/<ckpt_id>.json      one CheckpointMeta, serialized with dataclasses.asdict

``boto3`` is imported at module top level so a missing dependency fails loudly with
``ImportError`` the moment this module is imported, rather than at first use.

Wire it via config, e.g. ``artifact = "s3://mdlp-artifacts"``. For MinIO, pass the
endpoint and credentials through ``cfg.options``::

    artifact = {
        backend = "s3"
        dsn = "s3://mdlp-artifacts"
        options = {
            endpoint_url = "http://localhost:9000",
            region_name = "us-east-1",
            aws_access_key_id = "minioadmin",
            aws_secret_access_key = "minioadmin",
        }
    }
"""
from __future__ import annotations

import dataclasses
import json
from typing import Iterator

import boto3

from ..config import RoleConfig
from ..schemas import CheckpointMeta

# --- key layout -------------------------------------------------------------

_CHECKPOINT_PREFIX = "checkpoints/"
_DATASET_PREFIX = "datasets/"
_REGISTRY_PREFIX = "registry/"


class S3ArtifactStore:
    """Object-store artifact backend (checkpoints, datasets, model registry).

    Holds a single boto3 S3 client for the lifetime of the store. The target bucket
    is ensured to exist at construction time (created if missing). Call :meth:`close`
    to release the client.
    """

    def __init__(self, cfg: RoleConfig) -> None:
        """Build an S3 client from ``cfg`` and ensure the target bucket exists.

        ``cfg.dsn`` is an ``s3://bucket`` URL; the bucket name is parsed from it.
        ``cfg.options`` may carry ``endpoint_url`` (for MinIO), ``region_name``,
        ``aws_access_key_id`` and ``aws_secret_access_key``. Any of these that are
        absent fall back to boto3's normal credential/region resolution chain.

        The bucket is created idempotently: an already-existing bucket that we own
        (``BucketAlreadyOwnedByYou``) or that already exists under our account
        (``BucketAlreadyExists``) is treated as success.
        """
        self._bucket = self._parse_bucket(cfg.dsn)

        options = cfg.options or {}
        client_kwargs: dict[str, object] = {}
        for key in (
            "endpoint_url",
            "region_name",
            "aws_access_key_id",
            "aws_secret_access_key",
        ):
            if options.get(key) is not None:
                client_kwargs[key] = options[key]

        self._client = boto3.client("s3", **client_kwargs)
        self._ensure_bucket()

    # --- setup helpers ------------------------------------------------------

    @staticmethod
    def _parse_bucket(dsn: str) -> str:
        """Extract the bucket name from an ``s3://bucket[/...]`` DSN."""
        rest = dsn.split("://", 1)[1] if "://" in dsn else dsn
        bucket = rest.split("/", 1)[0].strip()
        if not bucket:
            raise ValueError(f"could not parse a bucket name from dsn {dsn!r}")
        return bucket

    def _ensure_bucket(self) -> None:
        """Create the bucket if it does not already exist; ignore already-owned races.

        ``create_bucket`` is used directly (rather than a head/get pre-check) so the
        common "fresh bucket" path is a single call. The two already-exists error
        codes are swallowed because they mean the postcondition (bucket present and
        ours) already holds.
        """
        try:
            self._client.create_bucket(Bucket=self._bucket)
        except self._client.exceptions.BucketAlreadyOwnedByYou:
            pass
        except self._client.exceptions.BucketAlreadyExists:
            pass

    # --- checkpoints --------------------------------------------------------

    def put_checkpoint(self, ckpt_id: str, data: bytes) -> str:
        """Store the checkpoint blob under ``checkpoints/<ckpt_id>`` and return its URI.

        The returned value is the ``s3://bucket/key`` URI of the written object.
        """
        key = f"{_CHECKPOINT_PREFIX}{ckpt_id}"
        self._client.put_object(Bucket=self._bucket, Key=key, Body=data)
        return f"s3://{self._bucket}/{key}"

    def get_checkpoint(self, ckpt_id: str) -> bytes:
        """Read and return the raw bytes of the checkpoint ``ckpt_id``."""
        key = f"{_CHECKPOINT_PREFIX}{ckpt_id}"
        resp = self._client.get_object(Bucket=self._bucket, Key=key)
        return resp["Body"].read()

    # --- datasets -----------------------------------------------------------

    def put_dataset(self, dataset_id: str, data: bytes) -> str:
        """Store the dataset blob under ``datasets/<dataset_id>`` and return its URI.

        The returned value is the ``s3://bucket/key`` URI of the written object.
        """
        key = f"{_DATASET_PREFIX}{dataset_id}"
        self._client.put_object(Bucket=self._bucket, Key=key, Body=data)
        return f"s3://{self._bucket}/{key}"

    # --- registry -----------------------------------------------------------

    def register(self, meta: CheckpointMeta) -> None:
        """Write ``meta`` as ``registry/<ckpt_id>.json`` (overwriting any prior entry).

        The dataclass is serialized with :func:`dataclasses.asdict` so promotion
        (e.g. flipping ``stage`` from ``probation`` to ``merged``) is just a re-register.
        """
        key = f"{_REGISTRY_PREFIX}{meta.ckpt_id}.json"
        body = json.dumps(dataclasses.asdict(meta)).encode("utf-8")
        self._client.put_object(
            Bucket=self._bucket,
            Key=key,
            Body=body,
            ContentType="application/json",
        )

    def registry(self) -> Iterator[CheckpointMeta]:
        """Yield every registered :class:`CheckpointMeta` (one per ``registry/*.json``).

        Listing is paginated so the full registry is enumerated regardless of size.
        Order is not guaranteed (it follows S3's lexicographic key listing).
        """
        paginator = self._client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self._bucket, Prefix=_REGISTRY_PREFIX):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                if not key.endswith(".json"):
                    continue
                resp = self._client.get_object(Bucket=self._bucket, Key=key)
                payload = json.loads(resp["Body"].read().decode("utf-8"))
                yield CheckpointMeta(**payload)

    def gc(self, keep: int = 10) -> None:
        """Retain the newest ``keep`` checkpoints by ``created_ts``; delete older ones.

        Deletion removes both the checkpoint object (``checkpoints/<ckpt_id>``) and its
        registry entry (``registry/<ckpt_id>.json``). Entries whose ``stage`` is
        ``"merged"`` are NEVER deleted — promoted checkpoints are protected regardless
        of age — and they do not consume a retention slot.

        Only ``probation`` (i.e. non-merged) checkpoints compete for the ``keep`` slots:
        the newest ``keep`` are retained, the remainder are garbage-collected.
        """
        metas = list(self.registry())

        protected = [m for m in metas if m.stage == "merged"]
        candidates = [m for m in metas if m.stage != "merged"]

        # Newest first by created_ts; everything past `keep` is collected.
        candidates.sort(key=lambda m: m.created_ts, reverse=True)
        to_delete = candidates[keep:] if keep >= 0 else candidates

        # Defensive: never let a merged entry slip into the delete set.
        protected_ids = {m.ckpt_id for m in protected}
        for meta in to_delete:
            if meta.ckpt_id in protected_ids:
                continue
            self._delete_object(f"{_CHECKPOINT_PREFIX}{meta.ckpt_id}")
            self._delete_object(f"{_REGISTRY_PREFIX}{meta.ckpt_id}.json")

    def _delete_object(self, key: str) -> None:
        """Delete one object by key (idempotent — S3 delete of a missing key is a no-op)."""
        self._client.delete_object(Bucket=self._bucket, Key=key)

    # --- lifecycle ----------------------------------------------------------

    def close(self) -> None:
        """Release the underlying boto3 client. Safe to call more than once."""
        client = getattr(self, "_client", None)
        if client is not None:
            client.close()
            self._client = None
