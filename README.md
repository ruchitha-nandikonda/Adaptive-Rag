# Adaptive RAG - Agentic AI Chatbot

[![Python 3.9+](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Latest-green.svg)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.5.4-orange.svg)](https://python.langchain.com/langgraph/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Latest-red.svg)](https://streamlit.io/)

## Overview

**Adaptive RAG** is a multi-agent AI chatbot powered by adaptive retrieval-augmented generation. A supervisor agent dynamically routes every query to the best-fit specialist — combining document understanding, live web search, code generation, summarization, and general knowledge in a single seamless conversation.

Upload any PDF or TXT document, ask a question in plain English, and the system picks the right expert automatically.

---

## Key Features

### Multi-Agent Supervisor Architecture
- **5 Specialist AI Agents** — Document, Web Search, Code, Summarizer, and General
- **Supervisor Routing** — A central supervisor classifies each query and delegates to the right agent
- **Fallback Handling** — Every agent falls back to general agent on failure, ensuring the user always gets a response

### Agent Evaluation & Observability
- **Evaluation Logging** — Every agent call is logged to `agent_eval_log.jsonl` with timestamp, agent selected, response preview, latency (ms), and success/failure status
- **Health Dashboard** — The `/health` endpoint exposes real-time eval stats: total queries, per-agent distribution, failure count, and success rate
- **Performance Tracking** — Latency measured per agent for identifying bottlenecks

### Document Intelligence
- **PDF & TXT Upload** — Upload files directly through the UI or API
- **FAISS Vector Search** — Fast local similarity search with persistent index
- **ReAct Agent** — Document agent uses a ReAct (Reasoning + Acting) loop with retriever tools
- **Relevance Grading** — Retrieved documents are automatically scored for relevance
- **Query Rewriting** — Queries are optimized and re-retrieved when initial results are insufficient

### Live Web Search
- **Tavily Integration** — Real-time web search for current events and information not in your documents

### Code Agent
- **Write, Explain & Debug** — Handles code-related queries using a specialized LLM prompt

### Summarizer Agent
- **Concise Summaries** — Retrieves relevant document context and condenses it into key points

### Chat & Session Management
- **Persistent Chat History** — Conversations saved per user, restored on login
- **Multiple Sessions** — Create, switch, and delete chat sessions
- **User Authentication** — Simple signup/login with local JSON-based auth
- **Auto-save** — Sessions persist automatically after each message

### Modern UI
- **Streamlit Web App** — Clean black & white design with sidebar navigation
- **Chat Sessions List** — Recent chats in the sidebar with one-click switching
- **Document Upload** — Upload files directly to the RAG backend
- **Analytics** — Per-session agent usage stats and export (TXT/JSON)

---

## Architecture

```
                    User (Streamlit UI)
                            |
                      FastAPI Backend
                            |
                  Supervisor (LangGraph)
                            |
       +----------+---------+---------+----------+
       |          |         |         |          |
   Document   Web Search   Code   Summarizer  General
    Agent       Agent      Agent    Agent      Agent
       |          |         |         |          |
   [ReAct +    Tavily      LLM    Retriever    LLM
    FAISS]    Search               + LLM
       |
   Grade Docs
    /      \
 Relevant?  No → Rewrite query → Re-retrieve
    |
 Generate answer
```

### How It Works

1. **User submits a query** via the Streamlit chat or API
2. **Supervisor** classifies the query and delegates to the best specialist agent
3. **Specialist agent** processes the query:
   - **Document Agent** — uses a ReAct agent with FAISS retriever tool, then grades relevance; rewrites and re-retrieves if insufficient, then generates final answer
   - **Web Search Agent** — searches the web via Tavily, then synthesizes an answer with LLM
   - **Code Agent** — writes, explains, or debugs code using a specialized LLM prompt
   - **Summarizer Agent** — retrieves document context from FAISS and produces a concise summary
   - **General Agent** — answers directly from LLM general knowledge
4. **Response** is returned with an agent label so the user knows which expert handled it

---

## Project Structure

```
Adaptive-Rag/
├── src/
│   ├── main.py                        # FastAPI entry point with health check
│   ├── api/
│   │   └── routes.py                  # /rag/query and /rag/documents/upload
│   ├── config/
│   │   ├── settings.py                # Env-based config (API keys, prompts)
│   │   └── prompts.yaml               # All LLM prompts for every agent
│   ├── core/
│   │   ├── config.py                  # Core settings (Qdrant, MongoDB env vars)
│   │   └── logger.py                  # Logging setup
│   ├── db/
│   │   └── mongo_client.py            # MongoDB client (optional)
│   ├── llms/
│   │   └── openai.py                  # OpenAI GPT-4o initialization
│   ├── memory/
│   │   ├── chat_history_mongo.py      # MongoDB-backed chat history
│   │   └── chathistory_in_memory.py   # In-memory chat history (default)
│   ├── models/
│   │   ├── state.py                   # LangGraph state definition
│   │   ├── agent_identifier.py        # Supervisor agent classification
│   │   ├── grade.py                   # Document relevance grading
│   │   ├── query_request.py           # API query request schema
│   │   ├── route_identifier.py        # Route classification model
│   │   └── verification_result.py     # Answer verification model
│   ├── rag/
│   │   ├── graph_builder.py           # Supervisor + 5 agent graph (LangGraph)
│   │   ├── retriever_setup.py         # FAISS vector store setup
│   │   ├── document_upload.py         # PDF/TXT processing and indexing
│   │   └── reAct_agent.py             # ReAct agent for document retrieval
│   └── tools/
│       ├── graph_tools.py             # Supervisor routing and doc grading logic
│       └── common_tools.py            # Shared utility functions
│
├── streamlit_app/
│   ├── home.py                        # Login / signup page
│   ├── pages/
│   │   └── chat.py                    # Chat UI with sessions and upload
│   └── utils/
│       ├── api_client.py              # Backend API client
│       └── auth.py                    # User auth + chat session persistence
│
├── Dockerfile                         # Container build
├── docker-compose.yml                 # Backend + frontend services
├── render.yaml                        # Render deployment blueprint
├── requirements.txt                   # Python dependencies
└── .env                               # API keys (not committed)
```

---

## Getting Started

### Prerequisites

- Python 3.9+
- OpenAI API key
- Tavily API key (for web search)

### Installation

```bash
git clone https://github.com/ruchitha-nandikonda/Adaptive-Rag.git
cd Adaptive-Rag

python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### Environment Setup

Create a `.env` file:

```env
OPENAI_API_KEY=your_openai_key
TAVILY_API_KEY=your_tavily_key
```

### Run Locally

```bash
# Terminal 1 — Backend
python -m uvicorn src.main:app --reload --port 8000

# Terminal 2 — Frontend
streamlit run streamlit_app/home.py
```

- **UI:** http://localhost:8501
- **API docs:** http://localhost:8000/docs

### Run with Docker

```bash
docker-compose up --build
```

---

## Deployment (Render)

The project includes a `render.yaml` blueprint for one-click deployment on Render:

1. Push to GitHub
2. Go to Render > **New > Blueprint** > connect your repo
3. Render creates two services: **backend** (FastAPI) and **frontend** (Streamlit)
4. Set environment variables in the Render dashboard:
   - `OPENAI_API_KEY`
   - `TAVILY_API_KEY`
   - `PYTHON_BASE_URL` (on frontend — set to your backend's Render URL)

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/` | Root status check |
| `GET`  | `/health` | Health check with eval stats, agent distribution, and success rate |
| `POST` | `/rag/query` | Submit a query — routed to the best agent |
| `POST` | `/rag/documents/upload` | Upload PDF/TXT for indexing |

### Query Example

```bash
curl -X POST http://localhost:8000/rag/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Summarize my document", "session_id": "user_123"}'
```

### Health / Eval Stats Example

```bash
curl http://localhost:8000/health
```

```json
{
  "status": "healthy",
  "agents": ["document", "web_search", "code", "summarizer", "general"],
  "documents_indexed": true,
  "eval_stats": {
    "total_queries": 42,
    "agent_distribution": {
      "document_agent": 15,
      "web_search_agent": 10,
      "code_agent": 8,
      "summarizer_agent": 5,
      "general_agent": 4
    },
    "failures": 1,
    "success_rate": "97.6%"
  }
}
```

### Upload Example

```bash
curl -X POST http://localhost:8000/rag/documents/upload \
  -H "X-Description: Research paper on AI" \
  -F "file=@document.pdf"
```

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| LLM | OpenAI GPT-4o |
| Orchestration | LangGraph |
| Framework | LangChain |
| Backend | FastAPI + Uvicorn |
| Frontend | Streamlit |
| Vector Store | FAISS |
| Web Search | Tavily |
| Chat Memory | In-memory (MongoDB optional) |
| Auth | Local JSON-based |
| Deployment | Docker, Render |

---

## Author

**Ruchitha Nandikonda**
- GitHub: [@ruchitha-nandikonda](https://github.com/ruchitha-nandikonda)
- Project: [Adaptive RAG](https://github.com/ruchitha-nandikonda/Adaptive-Rag)

---

## License

This project is licensed under the MIT License.
