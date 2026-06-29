"""Neo4j adapter for the MDLP GraphStore (the pathway graph).

Implements :class:`mdlp.stores.ports.GraphStore` on top of a Neo4j graph database
using the official ``neo4j`` Python driver. The pathway graph holds:

* ``(:Skill {name})`` nodes carrying ``status`` and ``suite_ref``, plus MCTS tree
  statistics ``visits``/``value`` accumulated by :meth:`Neo4jGraphStore.tree_backup`.
* ``[:PREREQ {weight, confidence}]`` edges encoding prerequisite structure; used by
  :meth:`Neo4jGraphStore.prereqs` and :meth:`Neo4jGraphStore.reach_weight`.
* ``[:TRANSITION {visits, value}]`` edges carrying running-mean transition rewards,
  maintained by :meth:`Neo4jGraphStore.update_transition`.

All writes go through ``driver.session()`` context managers with parameterized Cypher
(values are never string-formatted into the query). A uniqueness constraint on
``:Skill(name)`` is created at construction so ``MERGE`` is both correct and indexed.

Importing this module requires the ``neo4j`` package; if it is missing the import
fails with ``ImportError`` (there is no stub fallback).
"""
from __future__ import annotations

import os
from typing import Callable, List, Optional

from neo4j import GraphDatabase

from ..config import RoleConfig
from ..schemas import Edge, SkillNode


class Neo4jGraphStore:
    """GraphStore backed by Neo4j.

    Connection comes from ``cfg.dsn`` (a ``neo4j://host:port`` URI). Credentials are
    resolved, in order, from ``cfg.options["auth"]`` (a ``(user, password)`` pair), the
    ``NEO4J_USER``/``NEO4J_PASSWORD`` environment variables, then a ``("neo4j",
    "neo4j")`` default.
    """

    def __init__(self, cfg: RoleConfig) -> None:
        """Open a driver and ensure the ``:Skill(name)`` uniqueness constraint.

        :param cfg: Role config whose ``dsn`` is the bolt/neo4j URI and whose
            ``options["auth"]`` may carry a ``(user, password)`` tuple.
        """
        # neo4j v5+ REJECTS userinfo embedded in the URI ("Username is not supported in
        # the URI"), but setup-stores.sh writes `neo4j://neo4j@host:port`. Lift any embedded
        # user/password into `auth` and pass the driver a clean scheme://host:port URI.
        from urllib.parse import urlsplit, urlunsplit
        parts = urlsplit(cfg.dsn)
        host = parts.hostname or "localhost"
        netloc = f"{host}:{parts.port}" if parts.port else host
        uri = urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))
        auth = cfg.options.get("auth")
        if auth is None:
            auth = (
                parts.username or os.environ.get("NEO4J_USER", "neo4j"),
                parts.password or os.environ.get("NEO4J_PASSWORD", "neo4j"),
            )
        self._driver = GraphDatabase.driver(uri, auth=tuple(auth))
        with self._driver.session() as session:
            session.run(
                "CREATE CONSTRAINT skill_name_unique IF NOT EXISTS "
                "FOR (s:Skill) REQUIRE s.name IS UNIQUE"
            )

    def add_skill(self, node: SkillNode, prereqs: List[Edge]) -> None:
        """Upsert a skill node and its incoming prerequisite edges.

        MERGEs ``(:Skill {name})`` setting ``status`` and ``suite_ref``, then for each
        prerequisite :class:`Edge` MERGEs ``(prereq)-[:PREREQ]->(skill)`` carrying the
        edge's ``weight`` and ``confidence``. The edge's ``src`` is the prerequisite and
        ``dst`` is this skill.

        :param node: The skill to upsert.
        :param prereqs: Incoming prerequisite edges (``dst`` should be ``node.skill``).
        """
        with self._driver.session() as session:
            session.run(
                "MERGE (s:Skill {name: $name}) "
                "SET s.status = $status, s.suite_ref = $suite_ref",
                name=node.skill,
                status=node.status,
                suite_ref=node.suite_ref,
            )
            for edge in prereqs:
                session.run(
                    "MERGE (p:Skill {name: $src}) "
                    "MERGE (s:Skill {name: $dst}) "
                    "MERGE (p)-[r:PREREQ]->(s) "
                    "SET r.weight = $weight, r.confidence = $confidence",
                    src=edge.src,
                    dst=edge.dst,
                    weight=edge.weight,
                    confidence=edge.confidence,
                )

    def get_skill(self, skill: str) -> Optional[SkillNode]:
        """Fetch a skill node by name, or ``None`` if it does not exist.

        :param skill: The skill name to look up.
        :return: A :class:`SkillNode`, or ``None`` if absent.
        """
        with self._driver.session() as session:
            record = session.run(
                "MATCH (s:Skill {name: $name}) "
                "RETURN s.name AS name, s.status AS status, s.suite_ref AS suite_ref",
                name=skill,
            ).single()
        if record is None:
            return None
        return SkillNode(
            skill=record["name"],
            status=record["status"] if record["status"] is not None else "live",
            suite_ref=record["suite_ref"],
        )

    def prereqs(self, skill: str) -> List[Edge]:
        """Return the incoming ``:PREREQ`` edges for ``skill``.

        :param skill: The skill whose prerequisites to fetch.
        :return: One :class:`Edge` per prerequisite, with ``kind="prereq"``, ``src`` the
            prerequisite skill and ``dst`` this skill.
        """
        with self._driver.session() as session:
            records = session.run(
                "MATCH (p:Skill)-[r:PREREQ]->(s:Skill {name: $name}) "
                "RETURN p.name AS src, s.name AS dst, "
                "       coalesce(r.weight, 1.0) AS weight, "
                "       coalesce(r.confidence, 1.0) AS confidence",
                name=skill,
            ).data()
        return [
            Edge(
                src=rec["src"],
                dst=rec["dst"],
                kind="prereq",
                weight=rec["weight"],
                confidence=rec["confidence"],
            )
            for rec in records
        ]

    def reach_weight(self, skill: str, p_mastered: Callable[[str], float]) -> float:
        """Soft reachability: product over prerequisites of ``p_mastered(prereq)``.

        Runs ONE query to fetch the prerequisite skill names, then evaluates
        ``p_mastered`` in Python and multiplies the results. Returns ``1.0`` when the
        skill has no prerequisites (the empty product).

        :param skill: The skill whose reachability to compute.
        :param p_mastered: Maps a prerequisite skill name to its mastery probability.
        :return: The product of mastery probabilities over all prerequisites.
        """
        with self._driver.session() as session:
            records = session.run(
                "MATCH (p:Skill)-[:PREREQ]->(s:Skill {name: $name}) "
                "RETURN p.name AS name",
                name=skill,
            ).data()
        weight = 1.0
        for rec in records:
            weight *= p_mastered(rec["name"])
        return weight

    def update_transition(self, src: str, dst: str, reward: float) -> None:
        """Update the running-mean reward on the ``src -> dst`` transition edge.

        MERGEs ``(:Skill {src})-[:TRANSITION]->(:Skill {dst})``, increments ``visits``,
        then folds ``reward`` into ``value`` as an incremental mean
        (``value += (reward - value) / visits``). First touch starts ``visits``/``value``
        at 0 via ``coalesce``.

        :param src: Source skill name.
        :param dst: Destination skill name.
        :param reward: The observed transition reward.
        """
        with self._driver.session() as session:
            session.run(
                "MERGE (a:Skill {name: $src}) "
                "MERGE (b:Skill {name: $dst}) "
                "MERGE (a)-[t:TRANSITION]->(b) "
                "SET t.visits = coalesce(t.visits, 0) + 1, "
                "    t.value = coalesce(t.value, 0.0) "
                "              + ($reward - coalesce(t.value, 0.0)) / "
                "                (coalesce(t.visits, 0) + 1)",
                src=src,
                dst=dst,
                reward=reward,
            )

    def tree_backup(self, node: str, reward: float, *, gamma: float = 1.0) -> None:
        """Back up a reward into a node's MCTS statistics (discounted running mean).

        On ``(:Skill {node})``: increments ``visits`` and updates ``value`` as
        ``value = gamma*value + (reward - gamma*value) / visits``. With ``gamma=1.0``
        this is the plain incremental mean; ``gamma<1.0`` discounts prior value before
        folding in the new reward. First touch starts ``visits``/``value`` at 0 via
        ``coalesce``.

        :param node: The skill node to back up into.
        :param reward: The reward to incorporate.
        :param gamma: Discount applied to the prior value (default ``1.0``).
        """
        with self._driver.session() as session:
            session.run(
                "MERGE (n:Skill {name: $node}) "
                "SET n.visits = coalesce(n.visits, 0) + 1, "
                "    n.value = $gamma * coalesce(n.value, 0.0) "
                "              + ($reward - $gamma * coalesce(n.value, 0.0)) / "
                "                (coalesce(n.visits, 0) + 1)",
                node=node,
                reward=reward,
                gamma=gamma,
            )

    def close(self) -> None:
        """Close the underlying Neo4j driver and its connection pool."""
        self._driver.close()
