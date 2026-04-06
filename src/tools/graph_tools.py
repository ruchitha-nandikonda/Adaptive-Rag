"""
Tools for graph routing and document grading in multi-agent system.
"""

from typing import Literal

from langchain_core.prompts import PromptTemplate

from src.config.settings import Config
from src.llms.openai import llm
from src.models.state import State
from src.models.verification_result import VerificationResult

config = Config()


def supervisor_router(state: State) -> Literal[
    "document_agent", "web_search_agent", "code_agent", "summarizer_agent", "general_agent"
]:
    """
    Route to the appropriate agent based on supervisor classification.
    """
    agent = state["current_agent"]
    print(f"[Supervisor] Routing to: {agent}")
    return agent


def routing_tool(state: State) -> Literal["retriever", "general_llm", "web_search"]:
    """
    Route the graph to the appropriate node based on query classification.
    """
    if state["route"] == "index":
        return "retriever"
    elif state["route"] == "general":
        return "general_llm"
    else:
        return "web_search"


def doc_tool(state: State) -> Literal["rewrite", "generate"]:
    """
    Determine whether the query needs rewriting based on grading score.
    """
    score = state["binary_score"]
    print(f"[doc_tool] Routing based on score: {score}")
    if score == "yes":
        return "generate"
    else:
        return "rewrite"


def verify_answer(state: State) -> Literal["__end__", "generate"]:
    """
    Verify whether the final answer is faithful to the retrieved context.
    """
    if state["route"] == "general":
        return "__end__"

    question = state["latest_query"]
    context = state["messages"][-1].content
    final_answer = state["messages"][-1].content

    verify_prompt = PromptTemplate(
        template=config.prompt("verify_prompt"),
        input_variables=["question", "context", "final_answer"]
    )
    llm_with_verification = llm.with_structured_output(VerificationResult)

    verify_chain = verify_prompt | llm_with_verification

    result = verify_chain.invoke({
        "question": question,
        "context": context,
        "final_answer": final_answer
    })

    if result.faithful:
        return "__end__"
    else:
        print("Generating again as answer is not faithful.")
        return "generate"
