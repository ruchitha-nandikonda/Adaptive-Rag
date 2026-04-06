"""
Chat page - clean black & white design.
"""

import uuid
import random
import json

import streamlit as st
import streamlit.components.v1 as components

from utils.api_client import PYTHON_BASE_URL, query_backend
from utils.auth import save_chat_session, load_chat_session, list_chat_sessions, delete_chat_session

st.set_page_config(page_title="Adaptive RAG", layout="wide", initial_sidebar_state="expanded")

if "authenticated" not in st.session_state or not st.session_state.authenticated:
    st.warning("Please login first.")
    st.switch_page("home.py")
    st.stop()

username = st.session_state.get("username", "User")

# ─── CSS ────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
    #MainMenu, footer, header { display: none !important; }
    [data-testid="stSidebarNav"] { display: none !important; }
    [data-testid="collapsedControl"] { display: none !important; }
    [data-testid="stHeader"] { display: none !important; }
    [data-testid="stToolbar"] { display: none !important; }
    [data-testid="stSidebarCollapsedControl"] { display: none !important; }
    [data-testid="stPageLink-NavLink"] { display: none !important; }
    /* Hide the sidebar collapse/nav icon */
    .st-emotion-cache-5r6ut5,
    .ed4y4ls0,
    [data-testid="stBaseButton-headerNoPadding"],
    button[kind="headerNoPadding"] {
        display: none !important;
    }
    .stApp * { font-family: 'Inter', sans-serif; }

    /* Sidebar */
    [data-testid="stSidebar"] {
        border-right: 1px solid #eee; min-width: 280px !important;
        transform: none !important;
    }
    [data-testid="stSidebar"] > div > div { padding: 1.5rem 1.2rem !important; }
    [data-testid="stSidebar"] .stButton button {
        border-radius: 8px !important; transition: all 0.2s !important;
        width: 100% !important;
    }
    [data-testid="stSidebar"] .stButton button:hover {
        background: #111 !important; color: #fff !important; border-color: #111 !important;
    }

    /* Hide "Press Enter" hint */
    [data-testid="InputInstructions"] { display: none !important; }

    /* Chat messages */
    [data-testid="stChatMessage"] {
        border-radius: 12px; margin-bottom: 0.5rem;
        animation: msgIn 0.3s ease-out;
    }
    @keyframes msgIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }

    /* Chat input - single line look, arrow inline */
    [data-testid="stChatInput"] { border-top: none !important; }
    [data-testid="stChatInput"] > div {
        border-radius: 12px !important; border: 1.5px solid #ddd !important;
        padding: 0 !important;
    }
    [data-testid="stChatInput"] textarea {
        border: none !important; border-radius: 12px !important;
        padding: 0.7rem 1rem !important; font-size: 0.85rem !important;
        min-height: 42px !important; max-height: 42px !important;
        resize: none !important;
    }
    [data-testid="stChatInput"] textarea:focus {
        box-shadow: none !important; outline: none !important;
    }
    [data-testid="stChatInput"] > div:focus-within {
        border-color: #111 !important;
    }
    [data-testid="stChatInput"] button {
        border-radius: 8px !important; min-height: 34px !important;
        width: 34px !important; margin: 4px 4px 4px 0 !important;
    }

    /* Sidebar section titles */
    .sb-title {
        font-size: 0.55rem; color: #aaa; letter-spacing: 2px;
        text-transform: uppercase; font-weight: 600; margin-bottom: 0.4rem;
        text-align: center;
    }

    /* New Chat button */
    [data-testid="stSidebar"] button[kind="secondary"][data-testid="stBaseButton-secondary"] {
        font-size: 0.75rem !important;
        padding: 0.4rem 0.6rem !important;
        min-height: unset !important;
    }

    /* Recent chat session rows — align delete button vertically */
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] {
        align-items: center !important;
    }
    /* Session buttons — smaller text, compact */
    [data-testid="stSidebar"] button[key^="sess_"],
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] .stButton button {
        font-size: 0.72rem !important;
        padding: 0.35rem 0.5rem !important;
        min-height: unset !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
    }
    /* Delete (✕) button — square, centered */
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] [data-testid="stColumn"]:last-child .stButton button {
        font-size: 0.65rem !important;
        padding: 0.3rem !important;
        min-height: unset !important;
        width: 28px !important;
        height: 28px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        border-radius: 6px !important;
    }
    .upload-list-title {
        font-size: 0.6rem;
        color: #b0b0b8;
        letter-spacing: 1.6px;
        text-transform: uppercase;
        margin: 0.9rem 0 0.35rem;
    }
    .upload-chip {
        font-size: 0.78rem;
        color: #4f4f5c;
        background: #f5f5f7;
        border: 1px solid #ececf1;
        border-radius: 999px;
        padding: 0.38rem 0.75rem;
        margin-bottom: 0.45rem;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    [data-testid="stTextInput"] input[aria-label="desc"] {
        border-radius: 12px !important;
        border: 1px solid #e3e3e8 !important;
        background: #fbfbfc !important;
        font-size: 0.82rem !important;
        padding: 0.72rem 0.9rem !important;
    }
    [data-testid="stTextInput"] input[aria-label="desc"]:focus {
        border-color: #111 !important;
        box-shadow: 0 0 0 3px rgba(17, 17, 17, 0.06) !important;
    }
</style>
""", unsafe_allow_html=True)

# ─── Init State ─────────────────────────────────────────────────────
if "session_id" not in st.session_state:
    st.session_state["session_id"] = str(uuid.uuid4())
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "agent_stats" not in st.session_state:
    st.session_state.agent_stats = {
        "Document": 0, "Web Search": 0, "Code": 0, "Summarizer": 0, "General": 0,
    }
if "uploaded_files" not in st.session_state:
    st.session_state.uploaded_files = {}
if "last_agent" not in st.session_state:
    st.session_state.last_agent = None
if "prefill_query" not in st.session_state:
    st.session_state.prefill_query = None
if "doc_desc" not in st.session_state:
    st.session_state.doc_desc = ""


def _save_current_session():
    """Save the current chat session if it has messages."""
    if st.session_state.chat_history:
        save_chat_session(
            username,
            st.session_state["session_id"],
            st.session_state.chat_history,
            st.session_state.agent_stats,
        )


def _switch_to_session(sid):
    """Save current session, then load a different one."""
    _save_current_session()
    history, stats = load_chat_session(username, sid)
    st.session_state["session_id"] = sid
    st.session_state.chat_history = history
    default_stats = {"Document": 0, "Web Search": 0, "Code": 0, "Summarizer": 0, "General": 0}
    if stats:
        default_stats.update(stats)
    st.session_state.agent_stats = default_stats
    st.session_state.last_agent = None
    st.session_state.prefill_query = None


def _new_chat():
    """Save current session, then start a fresh one."""
    _save_current_session()
    st.session_state["session_id"] = str(uuid.uuid4())
    st.session_state.chat_history = []
    st.session_state.agent_stats = {
        "Document": 0, "Web Search": 0, "Code": 0, "Summarizer": 0, "General": 0,
    }
    st.session_state.last_agent = None
    st.session_state.prefill_query = None

# Avatar URLs
USER_AV = f"https://api.dicebear.com/9.x/initials/svg?seed={username}"
AI_AV = "https://api.dicebear.com/9.x/bottts-neutral/svg?seed=adaptiverag&eyes=bulging&mouth=smile01"

# ─── Sidebar ────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"<div style='text-align:center; font-weight:700; font-size:1rem; margin-bottom:0.2rem;'>Adaptive RAG</div>", unsafe_allow_html=True)
    st.markdown(f"<div style='text-align:center; color:#aaa; font-size:0.75rem; margin-bottom:1rem;'>Logged in as {username}</div>", unsafe_allow_html=True)

    # New Chat button
    st.button("+ New Chat", use_container_width=True, key="new_chat_btn", on_click=_new_chat)

    # Past sessions
    sessions = list_chat_sessions(username)
    if sessions:
        st.markdown('<div class="sb-title">Recent Chats</div>', unsafe_allow_html=True)
        for sid, title, _mtime in sessions[:10]:
            is_current = sid == st.session_state["session_id"]
            label = f"● {title}" if is_current else title
            col_chat, col_del = st.columns([5, 1])
            with col_chat:
                st.button(
                    label, key=f"sess_{sid}", use_container_width=True,
                    disabled=is_current,
                    on_click=_switch_to_session, args=(sid,),
                )
            with col_del:
                if not is_current:
                    st.button("✕", key=f"del_{sid}", on_click=delete_chat_session, args=(username, sid))

    st.markdown("---")

    # Upload
    st.markdown('<div class="sb-title">Documents</div>', unsafe_allow_html=True)
    upload_component = f"""
    <style>
        * {{
            box-sizing: border-box;
            font-family: 'Inter', sans-serif;
        }}
        body {{
            margin: 0;
            background: transparent;
        }}
        .upload-shell {{
            border: 1px solid #e5e7eb;
            border-radius: 16px;
            padding: 14px;
            background: #fbfbfc;
        }}
        .upload-copy {{
            color: #6b7280;
            font-size: 12px;
            line-height: 1.5;
            margin-bottom: 12px;
        }}
        .upload-label {{
            display: block;
            font-size: 12px;
            font-weight: 600;
            color: #374151;
            margin-bottom: 6px;
        }}
        .upload-textarea {{
            width: 100%;
            border: 1px solid #d1d5db;
            border-radius: 12px;
            background: #ffffff;
            color: #111827;
            font-size: 14px;
        }}
        .upload-file-row {{
            display: flex;
            flex-direction: column;
            gap: 8px;
        }}
        .upload-file-input {{
            display: none;
        }}
        .upload-file-trigger {{
            width: 100%;
            border: 1px solid #d1d5db;
            border-radius: 12px;
            background: #ffffff;
            color: #111827;
            font-size: 14px;
            font-weight: 600;
            padding: 10px 12px;
            cursor: pointer;
            text-align: center;
        }}
        .upload-file-trigger:hover {{
            border-color: #9ca3af;
        }}
        .upload-file-summary {{
            min-height: 18px;
            color: #6b7280;
            font-size: 12px;
            line-height: 1.4;
            white-space: pre-wrap;
        }}
        .upload-textarea {{
            min-height: 92px;
            padding: 12px 14px;
            resize: vertical;
            margin-top: 8px;
        }}
        .upload-button {{
            width: 100%;
            margin-top: 10px;
            border: 1px solid #111827;
            background: #111827;
            color: #ffffff;
            border-radius: 12px;
            padding: 11px 14px;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
        }}
        .upload-button:disabled {{
            opacity: 0.55;
            cursor: not-allowed;
        }}
        .upload-status {{
            margin-top: 10px;
            font-size: 12px;
            line-height: 1.45;
            color: #4b5563;
            min-height: 18px;
            white-space: pre-wrap;
        }}
        .upload-status.error {{
            color: #b91c1c;
        }}
        .upload-status.success {{
            color: #047857;
        }}
    </style>
    <div class="upload-shell">
        <div class="upload-copy">Choose PDF or TXT files, add one short description, then upload them directly to the RAG backend.</div>
        <label class="upload-label" for="rag-files">Select documents</label>
        <div class="upload-file-row">
            <input id="rag-files" class="upload-file-input" type="file" accept=".pdf,.txt" multiple />
            <button id="rag-file-trigger" class="upload-file-trigger" type="button">Choose files</button>
            <div id="rag-file-summary" class="upload-file-summary">No files selected</div>
        </div>
        <textarea id="rag-description" class="upload-textarea" placeholder="Describe your files..."></textarea>
        <button id="rag-upload-button" class="upload-button" type="button">Upload files</button>
        <div id="rag-upload-status" class="upload-status"></div>
    </div>
    <script>
        const fileInput = document.getElementById("rag-files");
        const fileTrigger = document.getElementById("rag-file-trigger");
        const fileSummary = document.getElementById("rag-file-summary");
        const descriptionInput = document.getElementById("rag-description");
        const uploadButton = document.getElementById("rag-upload-button");
        const status = document.getElementById("rag-upload-status");
        const endpoint = "{PYTHON_BASE_URL}/rag/documents/upload";

        const setStatus = (message, tone="") => {{
            status.className = `upload-status ${{tone}}`.trim();
            status.textContent = message;
        }};

        const updateFileSummary = () => {{
            const files = Array.from(fileInput.files || []);
            if (!files.length) {{
                fileSummary.textContent = "No files selected";
                return;
            }}
            if (files.length === 1) {{
                fileSummary.textContent = files[0].name;
                return;
            }}
            fileSummary.textContent = `${{files.length}} files selected`;
        }};

        fileTrigger.addEventListener("click", () => {{
            fileInput.click();
        }});

        fileInput.addEventListener("change", updateFileSummary);

        uploadButton.addEventListener("click", async () => {{
            const files = Array.from(fileInput.files || []);
            const description = descriptionInput.value.trim();

            if (!files.length) {{
                setStatus("Select at least one PDF or TXT file.", "error");
                return;
            }}

            if (!description) {{
                setStatus("Add a short description before uploading.", "error");
                return;
            }}

            uploadButton.disabled = true;
            setStatus(`Uploading ${{files.length}} file${{files.length === 1 ? "" : "s"}}...`);

            const successes = [];
            const failures = [];

            for (const file of files) {{
                const formData = new FormData();
                formData.append("file", file, file.name);
                formData.append("description_form", description);

                try {{
                    const response = await fetch(endpoint, {{
                        method: "POST",
                        body: formData
                    }});

                    if (response.ok) {{
                        successes.push(file.name);
                    }} else {{
                        const errorText = await response.text();
                        failures.push(`${{file.name}} (${{response.status}}: ${{errorText}})`);
                    }}
                }} catch (error) {{
                    failures.push(`${{file.name}} (${{error?.message || "network error"}})`);
                }}
            }}

            if (failures.length) {{
                const successLine = successes.length ? `Uploaded: ${{successes.join(", ")}}` : "";
                const failureLine = `Failed: ${{failures.join(", ")}}`;
                setStatus([successLine, failureLine].filter(Boolean).join("\\n"), successes.length ? "error" : "error");
            }} else {{
                setStatus(`Uploaded: ${{successes.join(", ")}}`, "success");
                fileInput.value = "";
                updateFileSummary();
                descriptionInput.value = "";
            }}

            uploadButton.disabled = false;
        }});
    </script>
    """
    components.html(upload_component, height=360, scrolling=False)

    st.markdown("---")

    # Analytics
    st.markdown('<div class="sb-title">Analytics</div>', unsafe_allow_html=True)
    total = sum(st.session_state.agent_stats.values())
    if total > 0:
        for agent, count in st.session_state.agent_stats.items():
            if count > 0:
                st.markdown(f"<div style='display:flex;justify-content:space-between;font-size:0.8rem;padding:0.2rem 0;'><span>{agent}</span><span style='font-weight:600;'>{count}</span></div>", unsafe_allow_html=True)
        st.caption(f"Total: {total}")
    else:
        st.caption("No queries yet")

    st.markdown("---")

    # Export
    st.markdown('<div class="sb-title">Export</div>', unsafe_allow_html=True)
    if st.session_state.chat_history:
        col1, col2 = st.columns(2)
        with col1:
            txt = "\n\n".join([f"{'You' if e['role']=='user' else 'AI'}: {e['text']}" for e in st.session_state.chat_history])
            st.download_button(".txt", txt, file_name="chat.txt", use_container_width=True)
        with col2:
            st.download_button(".json", json.dumps(st.session_state.chat_history, indent=2), file_name="chat.json", use_container_width=True)
    else:
        st.caption("Chat to enable export")

    st.markdown("---")
    if st.button("Logout", use_container_width=True):
        _save_current_session()
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.switch_page("home.py")

# ─── Title (only shown during chat) ────────────────────────────────
if st.session_state.chat_history or st.session_state.prefill_query is not None:
    st.markdown(
        "<div style='text-align:center; font-weight:800; font-size:1.5rem; color:#111; padding:0.5rem 0 0.3rem;'>Adaptive RAG</div>",
        unsafe_allow_html=True,
    )

# ─── Welcome ────────────────────────────────────────────────────────
if not st.session_state.chat_history and st.session_state.prefill_query is None:
    st.markdown(f"""
    <div style="text-align:center; padding: 2.5rem 1rem 0.5rem;">
        <div style="font-size:2.2rem; font-weight:800; color:#111; margin-bottom:0.3rem;">Adaptive RAG</div>
        <div style="font-size:0.85rem; color:#aaa; margin-bottom:2rem;">Welcome, {username}. Ask anything below.</div>
        <div style="font-size:0.85rem; color:#777; line-height:1.8; max-width:420px; margin:0 auto 2rem;">
            Your question gets routed to the right specialist automatically:
            documents, web search, code, summaries, or general knowledge.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Agent cards
    cols = st.columns(5)
    for i, (name, desc) in enumerate([
        ("Document", "Reads your uploaded PDFs"),
        ("Web Search", "Live internet results"),
        ("Code", "Writes and debugs code"),
        ("Summarizer", "Key points from text"),
        ("General", "Chat and knowledge"),
    ]):
        with cols[i]:
            st.markdown(f"""
            <div style="background:#f9f9f9; border:1px solid #eee; border-radius:10px;
                        padding:0.7rem; text-align:center; min-height:70px;">
                <div style="font-size:0.75rem; font-weight:600; color:#222;">{name}</div>
                <div style="font-size:0.55rem; color:#aaa; margin-top:0.15rem;">{desc}</div>
            </div>
            """, unsafe_allow_html=True)

    # Try asking - styled to match the specialist cards
    st.markdown("""
    <style>
        .try-card .stButton > button {
            background: #f9f9f9 !important;
            border: 1px solid #eee !important;
            border-radius: 10px !important;
            color: #222 !important;
            font-size: 0.62rem !important;
            font-weight: 600 !important;
            padding: 0.7rem !important;
            min-height: 70px !important;
            line-height: 1.35 !important;
            transition: all 0.2s ease !important;
            box-shadow: none !important;
        }
        .try-card .stButton > button:hover {
            border-color: #d8d8d8 !important;
            background: #f4f4f4 !important;
            color: #111 !important;
            transform: translateY(-1px) !important;
        }
    </style>
    <div style="text-align:center; font-size:0.6rem; color:#bbb; letter-spacing:2px; text-transform:uppercase; margin:2rem 0 0.6rem;">Try asking</div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="try-card">', unsafe_allow_html=True)
    _, t1, t2, t3, _ = st.columns([1.3, 1, 1, 1, 1.3])
    for col, (title, key) in zip([t1, t2, t3], [
        ("Summarize doc", "try_0"),
        ("Tokyo weather", "try_1"),
        ("Python code", "try_2"),
    ]):
        with col:
            if st.button(title, key=key, use_container_width=True):
                st.session_state.prefill_query = title
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

# ─── Process prefilled query ────────────────────────────────────────
if st.session_state.prefill_query:
    query = st.session_state.prefill_query
    st.session_state.prefill_query = None

    st.chat_message("user", avatar=USER_AV).write(query)
    st.session_state.chat_history.append({"role": "user", "text": query})

    spinners = ["Routing to the right agent...", "Processing your query...", "Finding the best answer..."]
    with st.chat_message("assistant", avatar=AI_AV):
        with st.spinner(random.choice(spinners)):
            response = query_backend(query, st.session_state["session_id"])
        agent_label = response["agent_label"]
        content = response["content"]
        st.caption(f"Handled by **{agent_label}**")
        st.write(content)

    st.session_state.chat_history.append({"role": "assistant", "text": content, "agent_label": agent_label})
    for key in st.session_state.agent_stats:
        if key in agent_label:
            st.session_state.agent_stats[key] += 1
            break
    st.session_state.last_agent = agent_label
    _save_current_session()

# ─── Chat History ───────────────────────────────────────────────────
if st.session_state.prefill_query is None:
    for entry in st.session_state.chat_history:
        role = entry["role"]
        av = USER_AV if role == "user" else AI_AV
        with st.chat_message(role, avatar=av):
            if role == "assistant" and "agent_label" in entry:
                st.caption(f"Handled by **{entry['agent_label']}**")
            st.write(entry["text"])

# ─── Chat Input ─────────────────────────────────────────────────────
user_input = st.chat_input("Ask anything...")

if user_input:
    st.chat_message("user", avatar=USER_AV).write(user_input)
    st.session_state.chat_history.append({"role": "user", "text": user_input})

    spinners = ["Routing to the right agent...", "Processing your query...", "Finding the best answer..."]
    with st.chat_message("assistant", avatar=AI_AV):
        with st.spinner(random.choice(spinners)):
            response = query_backend(user_input, st.session_state["session_id"])
        agent_label = response["agent_label"]
        content = response["content"]
        st.caption(f"Handled by **{agent_label}**")
        st.write(content)

    st.session_state.chat_history.append({"role": "assistant", "text": content, "agent_label": agent_label})
    for key in st.session_state.agent_stats:
        if key in agent_label:
            st.session_state.agent_stats[key] += 1
            break
    st.session_state.last_agent = agent_label
    _save_current_session()
    st.rerun()
