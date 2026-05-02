"""LangGraph orchestration — wires the four agents into a stateful pipeline.

Flow:

    planner ──► code_quality ──► security ──► report ──► END

State (``GraphState``) is passed by value between nodes. List-valued fields
(``quality_findings``, ``security_findings``, ``traces``, ``errors``) use an
append-reducer so later nodes accumulate rather than overwrite.
"""
from __future__ import annotations

from langgraph.graph import END, StateGraph

from app.agents.code_quality_agent import code_quality_agent
from app.agents.planner_agent import planner_agent
from app.agents.report_agent import report_agent
from app.agents.security_agent import security_agent
from app.state import GraphState


def build_graph():
    """Compile and return the LangGraph pipeline.

    Returns:
        A compiled ``CompiledGraph`` that accepts a :class:`GraphState` dict
        (at minimum ``{"target_path": "..."}``) and yields the final state.
    """
    graph = StateGraph(GraphState)
    graph.add_node("planner", planner_agent)
    graph.add_node("code_quality", code_quality_agent)
    graph.add_node("security", security_agent)
    graph.add_node("report", report_agent)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "code_quality")
    graph.add_edge("code_quality", "security")
    graph.add_edge("security", "report")
    graph.add_edge("report", END)

    return graph.compile()
