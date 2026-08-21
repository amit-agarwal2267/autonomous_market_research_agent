from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langgraph.prebuilt import ToolNode
from app.core.agent.state import AgentState
from app.core.agent.llm import call_llm
from app.core.agent import prompts
from app.core.agent.tools import tools
from app.errors.exceptions import LLMError
from app.logger import get_logger

logger = get_logger(__name__)


def plan_node(state: AgentState) -> dict:
    logger.info("Running plan_node | query=%s", state.get("query"))

    try:
        response = call_llm(
            system_prompt=prompts.PLANNER_SYSTEM_PROMPT,
            user_prompt=f"User Query: {state['query']}",
            json_mode=True
        )

        return {
            "research_plan": response,
            "iteration_count": state.get("iteration_count", 0),
            "messages": [
                HumanMessage(content=state["query"]),
                AIMessage(content=f"Research plan created:\n{response}")
            ]
        }
    except Exception as e:
        logger.error("plan_node failed: %s", str(e))
        raise LLMError(f"Planning failed: {str(e)}") from e


def researcher_node(state: AgentState) -> dict:
    logger.info("Running researcher_node | iteration=%s", state.get("iteration_count", 0))

    plan = state.get("research_plan") or state.get("refined_plan") or "No plan available"

    response = call_llm(
        system_prompt=prompts.RESEARCHER_SYSTEM_PROMPT.format(plan=plan),
        messages=state.get("messages", []),
        tools=tools
    )

    return {
        "messages": [response]
    }


tools_node = ToolNode(tools)


def analyze_node(state: AgentState) -> dict:
    logger.info("Running analyze_node")

    tool_results = [
        msg.content for msg in state.get("messages", [])
        if isinstance(msg, ToolMessage)
    ]
    collected_data = "\n\n".join(tool_results[-15:])

    analysis = call_llm(
        system_prompt=prompts.ANALYZE_SYSTEM_PROMPT,
        user_prompt=f"""Original Query: {state.get('query')}

Research Plan:
{state.get('research_plan')}

Collected Data:
{collected_data}"""
    )

    return {
        "analysis": analysis,
        "collected_data": tool_results,
        "messages": [AIMessage(content=f"Analysis completed:\n{analysis}")]
    }


def critique_node(state: AgentState) -> dict:
    logger.info("Running critique_node")

    response = call_llm(
        system_prompt=prompts.CRITIQUE_SYSTEM_PROMPT,
        user_prompt=f"""Original Query: {state.get('query')}

Research Plan:
{state.get('research_plan')}

Analysis:
{state.get('analysis')}

Number of iterations so far: {state.get('iteration_count', 0)}""",
        json_mode=True
    )

    try:
        import json
        parsed = json.loads(response) if isinstance(response, str) else response
        is_sufficient = parsed.get("is_sufficient", False)
        feedback = parsed.get("feedback", "")
    except Exception:
        is_sufficient = "sufficient" in str(response).lower()
        feedback = str(response)

    logger.info("Critique result | sufficient=%s", is_sufficient)

    return {
        "is_sufficient": is_sufficient,
        "critique_feedback": feedback,
        "messages": [AIMessage(content=f"Critique: sufficient={is_sufficient}\nFeedback: {feedback}")]
    }


def replanner_node(state: AgentState) -> dict:
    logger.info("Running replaner_node")

    current_iteration = state.get("iteration_count", 0) + 1

    new_plan = call_llm(
        system_prompt=prompts.REPLANNER_SYSTEM_PROMPT,
        user_prompt=f"""Original Query: {state.get('query')}

Previous Plan:
{state.get('research_plan')}

Critique Feedback:
{state.get('critique_feedback')}

Current Analysis:
{state.get('analysis')}"""
    )

    return {
        "refined_plan": new_plan,
        "research_plan": new_plan,
        "iteration_count": current_iteration,
        "is_sufficient": False,
        "messages": [AIMessage(content=f"Updated research plan (iteration {current_iteration}):\n{new_plan}")]
    }


def generate_report_node(state: AgentState) -> dict:
    logger.info("Running generate_report_node")

    report = call_llm(
        system_prompt=prompts.REPORT_SYSTEM_PROMPT,
        user_prompt=f"""Original User Query:
{state.get('query')}

Research Plan:
{state.get('research_plan')}

Final Analysis:
{state.get('analysis')}

Critique Feedback (if any):
{state.get('critique_feedback')}"""
    )

    return {
        "final_report": report,
        "messages": [AIMessage(content=report)]
    }