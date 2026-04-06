"""
Main FastAPI application entry point.
"""

import os
import json
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import router

app = FastAPI(
    title="Adaptive RAG API",
    description="Multi-Agent Orchestration RAG System",
    version="2.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
app.state.description_ = ""


@app.get("/")
async def root():
    """Root endpoint to verify API is running."""
    return {"message": "Adaptive RAG API is running", "version": "2.0.0"}


@app.get("/health")
async def health():
    """Health check endpoint for monitoring."""
    eval_log = os.path.join(os.path.dirname(__file__), "..", "agent_eval_log.jsonl")

    # Count eval logs
    total_queries = 0
    agent_counts = {}
    failures = 0
    if os.path.exists(eval_log):
        with open(eval_log, "r") as f:
            for line in f:
                try:
                    entry = json.loads(line)
                    total_queries += 1
                    agent = entry.get("agent_selected", "unknown")
                    agent_counts[agent] = agent_counts.get(agent, 0) + 1
                    if not entry.get("success", True):
                        failures += 1
                except json.JSONDecodeError:
                    pass

    faiss_exists = os.path.exists(
        os.path.join(os.path.dirname(__file__), "..", "faiss_index", "index.faiss")
    )

    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "2.0.0",
        "agents": ["document", "web_search", "code", "summarizer", "general"],
        "documents_indexed": faiss_exists,
        "eval_stats": {
            "total_queries": total_queries,
            "agent_distribution": agent_counts,
            "failures": failures,
            "success_rate": f"{((total_queries - failures) / total_queries * 100):.1f}%" if total_queries > 0 else "N/A",
        },
    }
