"""LangGraph workflow wiring planner to Playwright."""

from __future__ import annotations

from dataclasses import asdict

from langgraph.graph import END, StateGraph

from .browser import BrowserSession
from .planner import AgentState, parse_goal


def _run_step(state: AgentState, session: BrowserSession) -> AgentState:
    idx = state.get("step_index", 0)
    steps = state["steps"]
    log = list(state.get("log", []))

    if idx >= len(steps):
        state["finished"] = True
        return state

    action = steps[idx]
    kind = action["type"]
    try:
        if kind == "goto":
            snap = session.goto(action["url"])
            log.append(f"goto {action['url']}")
        elif kind == "click":
            snap = session.click_link_matching(action["pattern"])
            log.append(f"click /{action['pattern']}/")
        elif kind == "fill":
            snap = session.fill_form(action.get("fields", {}), action.get("submit") or None)
            log.append(f"fill {list(action.get('fields', {}).keys())}")
        elif kind == "extract":
            assert session.page
            snap = snapshot(session.page)
            urls = session.extract_links(state["start_url"])
            state["extracted"] = urls[:100]
            log.append(f"extracted {len(urls)} links")
        elif kind == "done":
            state["finished"] = True
            log.append(action.get("message", "done"))
            state["log"] = log
            state["step_index"] = idx + 1
            return state
        else:
            raise ValueError(f"unknown action {kind}")

        state["last_snapshot"] = asdict(snap)
    except Exception as exc:  # noqa: BLE001 — surface to CLI
        state["error"] = str(exc)
        state["finished"] = True
        log.append(f"error: {exc}")

    state["log"] = log
    state["step_index"] = idx + 1
    return state


def _should_continue(state: AgentState) -> str:
    if state.get("finished") or state.get("error"):
        return "end"
    if state.get("step_index", 0) >= len(state.get("steps", [])):
        return "end"
    return "continue"


def build_graph(session: BrowserSession):
    graph = StateGraph(AgentState)

    def node(state: AgentState) -> AgentState:
        return _run_step(state, session)

    graph.add_node("act", node)
    graph.set_entry_point("act")
    graph.add_conditional_edges("act", _should_continue, {"continue": "act", "end": END})
    return graph.compile()


def run_agent(goal: str, start_url: str, headless: bool = True) -> AgentState:
    plan = parse_goal(goal, start_url)
    initial: AgentState = {
        "goal": goal,
        "start_url": start_url,
        "steps": plan.steps,
        "step_index": 0,
        "log": [],
        "extracted": [],
        "finished": False,
    }
    with BrowserSession(headless=headless) as session:
        app = build_graph(session)
        return app.invoke(initial)
