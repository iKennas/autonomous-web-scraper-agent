"""Rule-based planner — maps goals to browser steps without an LLM."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal, TypedDict

ActionType = Literal["goto", "click", "fill", "extract", "done"]


class Action(TypedDict, total=False):
    type: ActionType
    url: str
    pattern: str
    fields: dict[str, str]
    submit: str
    message: str


@dataclass
class Plan:
    steps: list[Action]
    goal: str


def parse_goal(goal: str, start_url: str) -> Plan:
    g = goal.strip().lower()
    steps: list[Action] = [{"type": "goto", "url": start_url}]

    # "click login" / "open pricing"
    m = re.search(r"(?:click|open|go to)\s+([a-z][\w\s-]{1,40})", g)
    if m:
        steps.append({"type": "click", "pattern": m.group(1).strip()})

    # "fill email user@x.com password secret"
    fields: dict[str, str] = {}
    fill_section = goal
    m_fill = re.search(r"\bfill\b(.+)", goal, re.I)
    if m_fill:
        fill_section = m_fill.group(1)
    for pair in re.finditer(
        r"(\w+)\s*(?:=\s*)?(\"[^\"]+\"|'[^']+'|[^\s,;]+@[^\s,;]+|\S+)",
        fill_section,
        re.I,
    ):
        key, val = pair.group(1).lower(), pair.group(2).strip("\"'")
        if key in {"email", "password", "username", "name", "search", "query"}:
            fields[key] = val
    if fields:
        submit = "submit" if re.search(r"\b(submit|login|sign in|search)\b", g) else None
        steps.append({"type": "fill", "fields": fields, "submit": submit or ""})

    if re.search(r"\b(links|urls|harvest)\b", g):
        steps.append({"type": "extract"})

    steps.append({"type": "done", "message": "goal steps executed"})
    return Plan(steps=steps, goal=goal)


class AgentState(TypedDict, total=False):
    goal: str
    start_url: str
    steps: list[Action]
    step_index: int
    last_snapshot: dict
    extracted: list[str]
    log: list[str]
    finished: bool
    error: str
