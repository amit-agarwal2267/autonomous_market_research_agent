from typing import TypedDict, Optional, Annotated, List
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]
    
    query: str
    research_plan: Optional[str]
    refined_plan: Optional[str]
    collected_data: Optional[list]
    analysis: Optional[str]
    is_sufficient: Optional[bool]
    critique_feedback: Optional[str]
    iteration_count: int
    final_report: Optional[str]