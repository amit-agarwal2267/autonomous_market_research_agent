from dotenv import load_dotenv
load_dotenv()

from app.core.agent.graph import build_graph
from app.core.agent.state import AgentState


def main():
    print("🚀 Starting Autonomous Market Research Agent test...\n")

    # --------------------------------------------------
    # Hardcoded test query
    # --------------------------------------------------
    query = "Analyze the competitive landscape of AI coding assistants in 2026. Focus on Cursor, GitHub Copilot, and Windsurf. Include market positioning, strengths, weaknesses, and recent developments."

    print(f"📝 Query:\n{query}\n")
    print("-" * 80)

    # --------------------------------------------------
    # Build the graph
    # --------------------------------------------------
    graph = build_graph()

    # --------------------------------------------------
    # Initial state
    # --------------------------------------------------
    initial_state: AgentState = {
        "query": query,
        "messages": [],
        "research_plan": None,
        "refined_plan": None,
        "collected_data": [],
        "analysis": None,
        "is_sufficient": None,
        "critique_feedback": None,
        "iteration_count": 0,
        "final_report": None,
    }

    # --------------------------------------------------
    # Run the agent
    # --------------------------------------------------
    print("⏳ Running agent (this may take 1–3 minutes)...\n")

    try:
        final_state = graph.invoke(initial_state)

        print("\n" + "=" * 80)
        print("✅ AGENT FINISHED")
        print("=" * 80 + "\n")

        print("📊 Final Report:\n")
        print(final_state.get("final_report", "No report generated."))

        print("\n" + "-" * 80)
        print(f"Iterations used: {final_state.get('iteration_count', 0)}")
        print(f"Was research sufficient? → {final_state.get('is_sufficient')}")

    except Exception as e:
        print("\n❌ Error while running the agent:")
        print(str(e))
        raise


if __name__ == "__main__":
    main()