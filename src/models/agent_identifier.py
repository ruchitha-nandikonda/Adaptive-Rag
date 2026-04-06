"""
Agent identifier model for supervisor routing.
"""

from pydantic import BaseModel, Field


class AgentIdentifier(BaseModel):
    """Identifies which agent should handle a query."""

    agent: str = Field(
        description="The agent to route to. One of: document_agent, web_search_agent, code_agent, summarizer_agent, general_agent"
    )
