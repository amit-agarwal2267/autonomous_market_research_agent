from typing import Literal
from langgraph.graph import StateGraph, END
from app.core.agent.state import AgentState
from langgraph.prebuilt import ToolNode
from app.core.agent import nodes
from app.core.agent.tools import tools

def should_continue(state: AgentState) -> Literal["tools", "analyze"]:
    """
    Decide whether the researcher wants to call tools or is ready to move to analysis.
    """
    last_message = state["messages"][-1]
    
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "analyze"


def build_graph(connector=None):
    """
    Builds a fresh graph bound with tools for research.
    """
    graph = StateGraph(AgentState)

    graph.add_node("plan", nodes.plan_node)
    graph.add_node("researcher", nodes.researcher_node)
    graph.add_node("tools", ToolNode(tools))
    graph.add_node("analyze", nodes.analyze_node)
    graph.add_node("critique", nodes.critique_node)
    graph.add_node("replanner", nodes.replanner_node)
    graph.add_node("generate_report", nodes.generate_report_node)

    graph.set_entry_point("plan")
    graph.add_edge("plan", "researcher")
    graph.add_edge("researcher", "analyze")
    graph.add_edge("analyze", "critique")

    graph.add_conditional_edges(
        "researcher",
        should_continue,
        {
            "tools": "tools",
            "analyze": "analyze",
        },
    )
    graph.add_edge("tools", "researcher")

    graph.add_conditional_edges(
        "critique",
        lambda state: "generate_report" if state.get("is_sufficient") else "replanner",
        {
            "generate_report": "generate_report",
            "replanner": "replanner",
        },
    )

    graph.add_edge("generate_report", END)
    graph.add_edge("replanner", "researcher")

    return graph.compile()