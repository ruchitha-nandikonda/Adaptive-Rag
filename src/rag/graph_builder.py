"""
Multi-Agent Orchestration Graph Builder.

Implements a Supervisor pattern where a central supervisor agent
delegates tasks to specialized agents:
  - Document Agent: answers from uploaded documents
  - Web Search Agent: real-time web search
  - Code Agent: writes, explains, and debugs code
  - Summarizer Agent: condenses and summarizes content
  - General Agent: general knowledge and casual chat

Includes agent evaluation logging for quality tracking.
"""

import json
import os
import time
from datetime import datetime

from langchain_community.tools import TavilySearchResults
from langchain_core.messages import AIMessage
from langchain_core.prompts import PromptTemplate
from langgraph.constants import START, END
from langgraph.graph.state import StateGraph

from src.rag.retriever_setup import get_retriever
from src.rag.reAct_agent import get_agent_executor
from src.config.settings import Config
from src.llms.openai import llm
from src.models.agent_identifier import AgentIdentifier
from src.models.grade import Grade
from src.models.state import State
from src.tools.graph_tools import supervisor_router, doc_tool

config = Config()

# ─── EVALUATION LOGGER ──────────────────────────────────────────────
EVAL_LOG_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "agent_eval_log.jsonl")


def log_agent_evaluation(query, agent, response_preview, latency_ms, success):
    """Log agent decision and performance for evaluation."""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "query": query,
        "agent_selected": agent,
        "response_preview": response_preview[:200] if response_preview else "",
        "latency_ms": round(latency_ms, 1),
        "success": success,
    }
    try:
        with open(EVAL_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception as e:
        print(f"[Eval Logger] Failed to write: {e}")

AGENT_LABELS = {
    "document_agent": "📄 Document Agent",
    "web_search_agent": "🌐 Web Search Agent",
    "code_agent": "💻 Code Agent",
    "summarizer_agent": "📝 Summarizer Agent",
    "general_agent": "💬 General Agent",
}


# ─── SUPERVISOR NODE ────────────────────────────────────────────────
def supervisor(state: State):
    """
    Supervisor agent that classifies the query and delegates to the
    appropriate specialized agent.
    """
    question = state["messages"][-1].content

    # Get document context for classification
    retriever = get_retriever()
    context = retriever.invoke(question)
    print(f"[Supervisor] Classifying query: {question[:80]}...")

    try:
        llm_with_structured = llm.with_structured_output(AgentIdentifier)
        supervisor_prompt = PromptTemplate(
            template=config.prompt("supervisor_prompt"),
            input_variables=["question", "context"]
        )
        chain = supervisor_prompt | llm_with_structured
        result = chain.invoke({"question": question, "context": context})
        agent = result.agent
    except Exception as e:
        print(f"[Supervisor] Classification failed: {e}. Falling back to general_agent.")
        agent = "general_agent"

    # Validate agent name
    if agent not in AGENT_LABELS:
        print(f"[Supervisor] Unknown agent '{agent}', falling back to general_agent.")
        agent = "general_agent"

    label = AGENT_LABELS.get(agent, agent)
    print(f"[Supervisor] Delegating to: {label}")

    return {
        "messages": state["messages"],
        "current_agent": agent,
        "latest_query": question,
    }


# ─── DOCUMENT AGENT ─────────────────────────────────────────────────
def document_agent(state: State):
    """
    Retrieves and answers from uploaded documents using ReAct agent.
    Falls back to general_agent on failure.
    """
    print("[📄 Document Agent] Processing query...")
    question = state["latest_query"]
    start = time.time()

    try:
        executor = get_agent_executor()
        result = executor.invoke({"input": question})

        intermediate_steps = result.get("intermediate_steps", [])
        tool_calls = []
        if intermediate_steps:
            for action, tool_result in intermediate_steps:
                tool_calls.append({
                    "tool": action.tool,
                    "input": action.tool_input,
                })

        output = result["output"]
        new_message = AIMessage(
            content=output,
            additional_kwargs={"tool_calls": tool_calls},
        )

        log_agent_evaluation(question, "document_agent", output, (time.time() - start) * 1000, True)
        return {"messages": [new_message], "current_agent": "document_agent"}

    except Exception as e:
        print(f"[📄 Document Agent] Error: {e}. Falling back to general.")
        log_agent_evaluation(question, "document_agent", str(e), (time.time() - start) * 1000, False)
        fallback = llm.invoke(state["messages"])
        return {"messages": fallback, "current_agent": "general_agent"}


def doc_grade(state: State):
    """
    Grade the relevance of retrieved documents.
    """
    grading_prompt = PromptTemplate(
        template=config.prompt("grading_prompt"),
        input_variables=["question", "context"]
    )
    context = state["messages"][-1].content
    question = state["latest_query"]

    llm_with_grade = llm.with_structured_output(Grade)
    chain = grading_prompt | llm_with_grade
    result = chain.invoke({"question": question, "context": context})

    print(f"[📄 Document Agent] Grade: {result.binary_score}")
    return {"messages": state["messages"], "binary_score": result.binary_score}


def doc_rewrite(state: State):
    """
    Rewrite query for better document retrieval.
    """
    query = state["latest_query"]
    rewrite_prompt = PromptTemplate(
        template=config.prompt("rewrite_prompt"),
        input_variables=["query"]
    )
    chain = rewrite_prompt | llm
    result = chain.invoke({"query": query})
    print(f"[📄 Document Agent] Rewritten query: {result.content[:80]}...")
    return {"latest_query": result.content}


def doc_generate(state: State):
    """
    Generate final answer from document context.
    """
    context = state["messages"][-1].content
    generate_prompt = PromptTemplate(
        template=config.prompt("generate_prompt"),
        input_variables=["context"]
    )
    chain = generate_prompt | llm
    result = chain.invoke({"context": context})

    return {
        "messages": [{"role": "assistant", "content": result.content}],
        "current_agent": "document_agent",
    }


# ─── WEB SEARCH AGENT ───────────────────────────────────────────────
def web_search_agent(state: State):
    """
    Searches the web and generates an answer from results.
    Falls back to general_agent on failure.
    """
    print("[🌐 Web Search Agent] Searching...")
    question = state["latest_query"]
    start = time.time()

    try:
        search_tool = TavilySearchResults()
        search_results = search_tool.invoke(question)

        contents = [item["content"] for item in search_results if "content" in item]
        context = "\n\n".join(contents)

        web_prompt = PromptTemplate(
            template=config.prompt("web_search_agent_prompt"),
            input_variables=["context", "question"]
        )
        chain = web_prompt | llm
        result = chain.invoke({"context": context, "question": question})

        log_agent_evaluation(question, "web_search_agent", result.content, (time.time() - start) * 1000, True)
        return {
            "messages": [{"role": "assistant", "content": result.content}],
            "current_agent": "web_search_agent",
        }

    except Exception as e:
        print(f"[🌐 Web Search Agent] Error: {e}. Falling back to general.")
        log_agent_evaluation(question, "web_search_agent", str(e), (time.time() - start) * 1000, False)
        fallback = llm.invoke(state["messages"])
        return {"messages": fallback, "current_agent": "general_agent"}


# ─── CODE AGENT ──────────────────────────────────────────────────────
def code_agent(state: State):
    """
    Handles code-related queries: writing, explaining, debugging.
    """
    print("[💻 Code Agent] Processing...")
    question = state["latest_query"]
    start = time.time()

    try:
        code_prompt = PromptTemplate(
            template=config.prompt("code_agent_prompt"),
            input_variables=["question"]
        )
        chain = code_prompt | llm
        result = chain.invoke({"question": question})

        log_agent_evaluation(question, "code_agent", result.content, (time.time() - start) * 1000, True)
        return {
            "messages": [{"role": "assistant", "content": result.content}],
            "current_agent": "code_agent",
        }

    except Exception as e:
        print(f"[💻 Code Agent] Error: {e}. Falling back to general.")
        log_agent_evaluation(question, "code_agent", str(e), (time.time() - start) * 1000, False)
        fallback = llm.invoke(state["messages"])
        return {"messages": fallback, "current_agent": "general_agent"}


# ─── SUMMARIZER AGENT ───────────────────────────────────────────────
def summarizer_agent(state: State):
    """
    Summarizes content from documents or previous context.
    """
    print("[📝 Summarizer Agent] Summarizing...")
    question = state["latest_query"]
    start = time.time()

    try:
        retriever = get_retriever()
        docs = retriever.invoke(question)
        context = "\n\n".join([doc if isinstance(doc, str) else doc.page_content for doc in docs]) if docs else ""

        if not context or "No documents have been uploaded" in context:
            context = question

        summarizer_prompt = PromptTemplate(
            template=config.prompt("summarizer_agent_prompt"),
            input_variables=["context", "question"]
        )
        chain = summarizer_prompt | llm
        result = chain.invoke({"context": context, "question": question})

        log_agent_evaluation(question, "summarizer_agent", result.content, (time.time() - start) * 1000, True)
        return {
            "messages": [{"role": "assistant", "content": result.content}],
            "current_agent": "summarizer_agent",
        }

    except Exception as e:
        print(f"[📝 Summarizer Agent] Error: {e}. Falling back to general.")
        log_agent_evaluation(question, "summarizer_agent", str(e), (time.time() - start) * 1000, False)
        fallback = llm.invoke(state["messages"])
        return {"messages": fallback, "current_agent": "general_agent"}


# ─── GENERAL AGENT ──────────────────────────────────────────────────
def general_agent(state: State):
    """
    Handles general knowledge queries and casual conversation.
    """
    print("[💬 General Agent] Responding...")
    question = state["latest_query"] or state["messages"][-1].content
    start = time.time()

    result = llm.invoke(state["messages"])

    output = result.content if hasattr(result, "content") else str(result)
    log_agent_evaluation(question, "general_agent", output, (time.time() - start) * 1000, True)

    return {
        "messages": result,
        "current_agent": "general_agent",
    }


# ─── BUILD THE MULTI-AGENT GRAPH ────────────────────────────────────
graph = StateGraph(State)

# Add all nodes
graph.add_node("supervisor", supervisor)
graph.add_node("document_agent", document_agent)
graph.add_node("doc_grade", doc_grade)
graph.add_node("doc_generate", doc_generate)
graph.add_node("doc_rewrite", doc_rewrite)
graph.add_node("web_search_agent", web_search_agent)
graph.add_node("code_agent", code_agent)
graph.add_node("summarizer_agent", summarizer_agent)
graph.add_node("general_agent", general_agent)

# Entry point
graph.add_edge(START, "supervisor")

# Supervisor routes to agents
graph.add_conditional_edges("supervisor", supervisor_router)

# Document agent sub-flow
graph.add_edge("document_agent", "doc_grade")
graph.add_conditional_edges("doc_grade", doc_tool, {
    "generate": "doc_generate",
    "rewrite": "doc_rewrite",
})
graph.add_edge("doc_rewrite", "document_agent")
graph.add_edge("doc_generate", END)

# Other agents go straight to END
graph.add_edge("web_search_agent", END)
graph.add_edge("code_agent", END)
graph.add_edge("summarizer_agent", END)
graph.add_edge("general_agent", END)

# Compile
builder = graph.compile()
