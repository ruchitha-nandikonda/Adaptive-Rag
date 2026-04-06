"""
API routes for RAG operations.
"""

from typing import Annotated

from fastapi import APIRouter, UploadFile, File, Header, Form
from langchain_core.messages import HumanMessage, AIMessage

from src.memory.chathistory_in_memory import ChatInMemoryHistory
from src.models.query_request import QueryRequest
from src.rag.document_upload import documents
from src.rag.graph_builder import builder, AGENT_LABELS

router = APIRouter()


@router.post("/rag/query")
async def rag_query(req: QueryRequest):
    """
    Process a RAG query through the multi-agent system.
    """
    chat_history = ChatInMemoryHistory.get_session_history(req.session_id)
    chat_history.add_message(HumanMessage(content=req.query))

    result = builder.invoke({
        "messages": [HumanMessage(content=req.query)]
    })
    output_text = result["messages"][-1].content
    agent_used = result.get("current_agent", "unknown")
    agent_label = AGENT_LABELS.get(agent_used, agent_used)

    chat_history.add_message(AIMessage(content=output_text))

    return {
        "result": result["messages"][-1],
        "agent": agent_used,
        "agent_label": agent_label,
    }


@router.post("/rag/documents/upload")
async def upload_file(
    file: UploadFile = File(...),
    description_header: Annotated[str | None, Header(alias="X-Description")] = None,
    description_form: Annotated[str | None, Form()] = None,
):
    """
    Upload a document for RAG processing.
    """
    description = description_form or description_header
    if not description:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Description is required")

    status_upload = documents(description, file)
    return {"status": status_upload}
