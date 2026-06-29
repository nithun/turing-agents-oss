"""Agent discovery — link EVERY Turing agent (current and future) to MDLP.

The bridge is one-directional and file-native: MDLP reads the framework's
`.claude/agents/*.md` files; the framework never imports MDLP (it stays the optional
Layer 3 on top). Because the directory is globbed on every call and the StateStore is
schemaless, a NEW agent is linked automatically the moment its `.md` file exists — no
registration step. Each agent maps to a competence skill `agent:<name>`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class AgentInfo:
    name: str
    description: str = ""
    tools: list = field(default_factory=list)
    model: str = ""
    file: str = ""


def agent_skill(name: str) -> str:
    """The MDLP skill id for an agent's competence cell."""
    return f"agent:{name}"


def _frontmatter(text: str) -> dict:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fm: dict = {}
    key, buf = None, []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = re.match(r"^([A-Za-z_][\w-]*):\s?(.*)$", line)
        if m and not line[:1].isspace():
            if key is not None:
                fm[key] = " ".join(buf).strip()
            key, val = m.group(1), m.group(2).strip()
            if val in (">", ">-", "|", "|-", ""):
                buf = []
            else:
                fm[key] = val
                key, buf = None, []
        elif key is not None:
            buf.append(line.strip())
    if key is not None:
        fm[key] = " ".join(buf).strip()
    return fm


def discover_agents(project_root) -> list[AgentInfo]:
    """Every agent under `.claude/agents/*.md` — current and future."""
    d = Path(project_root) / ".claude" / "agents"
    if not d.exists():
        return []
    out = []
    for p in sorted(d.glob("*.md")):
        fm = _frontmatter(p.read_text(errors="ignore"))
        tools = [t.strip() for t in re.sub(r"[\[\]]", "", fm.get("tools", "")).split(",") if t.strip()]
        out.append(AgentInfo(
            name=fm.get("name") or p.stem,
            description=re.sub(r"\s+", " ", fm.get("description", "")).strip()[:200],
            tools=tools,
            model=fm.get("model", ""),
            file=str(p),
        ))
    return out
