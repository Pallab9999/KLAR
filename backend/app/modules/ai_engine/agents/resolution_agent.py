"""Auto-resolution agent using LangGraph and Anthropic."""

import logging
from typing import Annotated, Dict, List, TypedDict

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from app.config import settings
from app.modules.ai_engine.agents.tools import draft_email, post_slack_message, create_jira_ticket

logger = logging.getLogger(__name__)

# State definition
class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]
    bottleneck_data: Dict


# Define tools
tools = [draft_email, post_slack_message, create_jira_ticket]

def should_continue(state: AgentState):
    """Determine whether to continue or end."""
    messages = state["messages"]
    last_message = messages[-1]
    if last_message.tool_calls:
        return "tools"
    return END

def call_model(state: AgentState):
    """Invoke the model."""
    messages = state["messages"]
    
    # Initialize model
    model = ChatAnthropic(
        model="claude-3-5-sonnet-latest",
        api_key=settings.ANTHROPIC_API_KEY,
        temperature=0.1
    ).bind_tools(tools)
    
    response = model.invoke(messages)
    return {"messages": [response]}


def build_resolution_agent() -> StateGraph:
    """Build the LangGraph for bottleneck resolution."""
    workflow = StateGraph(AgentState)
    
    # Define nodes
    workflow.add_node("agent", call_model)
    workflow.add_node("tools", ToolNode(tools))
    
    # Define edges
    workflow.set_entry_point("agent")
    workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    workflow.add_edge("tools", "agent")
    
    return workflow.compile()


async def execute_bottleneck_resolution(bottleneck_id: str, title: str, description: str, suggested_actions: List[str]) -> str:
    """Execute the resolution agent on a specific bottleneck."""
    logger.info(f"Starting resolution agent for bottleneck: {title}")
    
    app = build_resolution_agent()
    
    system_prompt = f"""You are KLAR Auto-Resolve, an AI agent responsible for resolving organizational bottlenecks.
Your goal is to execute the suggested actions for the given bottleneck using the tools available to you.

Bottleneck Title: {title}
Description: {description}
Suggested Actions: {', '.join(suggested_actions)}

Determine the best course of action. You may draft an email, post to Slack, or create a Jira ticket to get the resolution started. 
Only take actions that make sense based on the suggested actions. Do not make up email addresses, use placeholders like [role]@company.com if needed."""

    state = {
        "messages": [
            SystemMessage(content=system_prompt),
            HumanMessage(content="Please begin resolving this bottleneck.")
        ],
        "bottleneck_data": {
            "id": bottleneck_id,
            "title": title
        }
    }
    
    # Run the graph
    result_state = await app.ainvoke(state)
    
    # Extract the final answer
    final_message = result_state["messages"][-1]
    return final_message.content
