"""Adapters that LINK the Turing Agents framework to MDLP.

One-directional and file-native: MDLP reads the framework's `.claude/` files; the
framework never imports MDLP. Every current and future agent is linked automatically.

  discover_agents(root)        -> every agent under .claude/agents/*.md
  ingest(root, stores)         -> project the file logs into the TruthStore
  project_competence(stores)   -> per-skill competence from the ingested evals
  link_project(root, stores)   -> do all three; return a per-agent summary
  AgentLearningLoop            -> the learning loop over agents (held-out verifier gated)
"""
from .agents import AgentInfo, agent_skill, discover_agents
from .learning import (
    AgentLearningLoop,
    AgentVerifier,
    BoardOutcomeVerifier,
    LiveRunnerVerifier,
    link_project,
    project_competence,
)
from .logs import classify_outcome, ingest
from .runner import ClaudeRunner, FakeRunner, Runner, RunResult, exact_check, schema_check

__all__ = [
    "AgentInfo", "agent_skill", "discover_agents",
    "ingest", "classify_outcome",
    "project_competence", "link_project",
    "AgentLearningLoop", "AgentVerifier", "BoardOutcomeVerifier", "LiveRunnerVerifier",
    "Runner", "RunResult", "ClaudeRunner", "FakeRunner", "exact_check", "schema_check",
]
