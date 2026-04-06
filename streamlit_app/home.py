"""
Login / Signup — minimal dark design.
"""

import base64
import os

import streamlit as st
import streamlit.components.v1 as components

from utils.auth import create_user, login_user

# Load hero image as base64
_hero_path = os.path.join(os.path.dirname(__file__), "static", "hero.jpeg")
with open(_hero_path, "rb") as _f:
    _hero_b64 = base64.b64encode(_f.read()).decode()

st.set_page_config(page_title="Adaptive RAG", layout="centered")

if st.session_state.get("authenticated"):
    st.switch_page("pages/chat.py")

if "auth_mode" not in st.session_state:
    st.session_state.auth_mode = None

st.markdown("""
<style>
    [data-testid="stSidebar"] { display: none; }
    #MainMenu, footer, header { visibility: hidden; }
    .stApp {
        background: #111111;
        position: relative;
    }
    .stApp::before {
        content: '';
        position: fixed; inset: 0; z-index: 0;
        background-image: url('data:image/jpeg;base64,""" + _hero_b64 + """');
        background-size: cover; background-position: center;
        filter: blur(8px) brightness(0.2);
        transform: scale(1.05);
    }
    .stApp > * { position: relative; z-index: 1; }
    .block-container { padding-top: 0 !important; max-width: 500px; }

    /* Inputs - dark bg so text is visible */
    .stTextInput input {
        background: rgba(0,0,0,0.6) !important;
        border: 1px solid rgba(255,255,255,0.12) !important;
        border-radius: 8px !important; color: rgba(255,255,255,0.9) !important;
        padding: 0.75rem 1rem !important; font-size: 0.85rem !important;
        caret-color: #fff !important;
    }
    .stTextInput input:focus {
        border-color: rgba(255,255,255,0.35) !important;
        box-shadow: 0 0 0 2px rgba(255,255,255,0.05) !important;
        background: rgba(0,0,0,0.7) !important;
    }
    .stTextInput input::placeholder { color: rgba(255,255,255,0.3) !important; }
    .stTextInput label {
        color: rgba(255,255,255,0.5) !important; font-size: 0.7rem !important;
        letter-spacing: 1px; text-transform: uppercase; font-weight: 500 !important;
    }

    /* Submit button */
    .stFormSubmitButton button {
        background: #fff !important; color: #111 !important;
        border: none !important; border-radius: 8px !important;
        padding: 0.75rem 2rem !important; font-weight: 600 !important;
        font-size: 0.85rem !important; transition: all 0.3s ease !important;
    }
    .stFormSubmitButton button:hover {
        background: rgba(255,255,255,0.85) !important;
        transform: translateY(-1px) !important;
    }

    /* All other buttons - turn white on hover */
    .stButton button {
        background: rgba(0,0,0,0.4) !important;
        color: rgba(255,255,255,0.7) !important;
        border: 1px solid rgba(255,255,255,0.12) !important;
        border-radius: 8px !important; padding: 0.8rem 1.5rem !important;
        font-size: 0.85rem !important; font-weight: 500 !important;
        transition: all 0.3s !important;
    }
    .stButton button:hover {
        background: #fff !important; color: #111 !important;
        border-color: #fff !important;
        transform: translateY(-1px) !important;
    }
</style>
""", unsafe_allow_html=True)

# Everything in one seamless HTML component — no separate box
_hero_html = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@200;300;400;500;600;700;800;900&display=swap');
    * { margin:0; padding:0; box-sizing:border-box; font-family:'Inter',sans-serif; }
    body { background: transparent; }

    .page {
        padding: 3rem 1.5rem 2rem; text-align: center;
        background: transparent; position: relative; overflow: hidden;
    }

    /* ── Animations ── */
    @keyframes fadeUp {
        from { opacity: 0; transform: translateY(25px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @keyframes fadeIn {
        from { opacity: 0; }
        to { opacity: 1; }
    }
    @keyframes widthGrow {
        from { width: 0; }
        to { width: 30px; }
    }
    @keyframes borderPulse {
        0%, 100% { border-color: rgba(255,255,255,0.1); }
        50% { border-color: rgba(255,255,255,0.25); }
    }
    @keyframes shimmer {
        0% { background-position: -200% center; }
        100% { background-position: 200% center; }
    }
    @keyframes slideRight {
        from { opacity: 0; transform: translateX(-10px); }
        to { opacity: 1; transform: translateX(0); }
    }

    .eyebrow {
        font-size: 0.6rem; color: rgba(255,255,255,0.35); letter-spacing: 4px;
        text-transform: uppercase; margin-bottom: 1.5rem; font-weight: 400;
        animation: fadeIn 0.8s ease both;
    }

    .title {
        font-size: 3.2rem; font-weight: 800; color: #ffffff;
        line-height: 1.05; margin-bottom: 1rem; letter-spacing: -1.5px;
        position: relative; z-index: 1;
        animation: fadeUp 0.8s ease both 0.2s;
        /* shimmer effect */
        background: linear-gradient(
            90deg,
            #fff 0%, #fff 40%,
            rgba(255,255,255,0.5) 50%,
            #fff 60%, #fff 100%
        );
        background-size: 200% auto;
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        background-clip: text;
        animation: fadeUp 0.8s ease both 0.2s, shimmer 4s linear infinite 2s;
    }

    .desc {
        font-size: 0.9rem; color: rgba(255,255,255,0.5); font-weight: 300;
        line-height: 1.8; max-width: 400px; margin: 0 auto 2.5rem;
        position: relative; z-index: 1;
        animation: fadeUp 0.8s ease both 0.4s;
    }

    /* Steps flow */
    .flow {
        display: flex; align-items: center; justify-content: center;
        gap: 0; margin-bottom: 2.5rem; position: relative; z-index: 1;
    }
    .flow-step {
        display: flex; flex-direction: column; align-items: center; width: 90px;
        animation: fadeUp 0.6s ease both;
    }
    .flow-step:nth-child(1) { animation-delay: 0.6s; }
    .flow-step:nth-child(3) { animation-delay: 0.8s; }
    .flow-step:nth-child(5) { animation-delay: 1.0s; }
    .flow-step:nth-child(7) { animation-delay: 1.2s; }

    .flow-icon {
        width: 36px; height: 36px; border-radius: 50%;
        border: 1px solid rgba(255,255,255,0.15); display: flex;
        align-items: center; justify-content: center; font-size: 0.6rem;
        margin-bottom: 0.4rem; color: rgba(255,255,255,0.5);
        background: rgba(255,255,255,0.03); letter-spacing: 0.5px;
        font-weight: 500; transition: all 0.3s;
        animation: borderPulse 3s ease-in-out infinite;
    }
    .flow-step:nth-child(3) .flow-icon { animation-delay: 0.5s; }
    .flow-step:nth-child(5) .flow-icon { animation-delay: 1s; }
    .flow-step:nth-child(7) .flow-icon { animation-delay: 1.5s; }

    .flow-icon:hover {
        border-color: #fff; color: #fff;
        background: rgba(255,255,255,0.08);
        transform: scale(1.15);
    }
    .flow-label { font-size: 0.7rem; color: rgba(255,255,255,0.6); font-weight: 500; }
    .flow-sub { font-size: 0.55rem; color: rgba(255,255,255,0.25); margin-top: 0.15rem; }
    .flow-line {
        height: 1px; background: rgba(255,255,255,0.1);
        margin-bottom: 1.2rem;
        animation: widthGrow 0.5s ease both;
    }
    .flow-line:nth-child(2) { animation-delay: 0.7s; }
    .flow-line:nth-child(4) { animation-delay: 0.9s; }
    .flow-line:nth-child(6) { animation-delay: 1.1s; }

    /* Agents */
    .agents-title {
        font-size: 0.6rem; color: rgba(255,255,255,0.3); letter-spacing: 3px;
        text-transform: uppercase; margin-bottom: 1rem;
        position: relative; z-index: 1;
        animation: fadeIn 0.6s ease both 1.4s;
    }
    .agents {
        display: flex; gap: 0.5rem; justify-content: center; flex-wrap: wrap;
        max-width: 450px; margin: 0 auto; position: relative; z-index: 1;
    }
    .ag {
        background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.07);
        border-radius: 6px; padding: 0.5rem 0.8rem; display: flex;
        align-items: center; gap: 0.4rem; cursor: default;
        transition: all 0.3s;
        animation: slideRight 0.5s ease both;
    }
    .ag:nth-child(1) { animation-delay: 1.5s; }
    .ag:nth-child(2) { animation-delay: 1.6s; }
    .ag:nth-child(3) { animation-delay: 1.7s; }
    .ag:nth-child(4) { animation-delay: 1.8s; }
    .ag:nth-child(5) { animation-delay: 1.9s; }
    .ag:hover {
        border-color: rgba(255,255,255,0.3); background: rgba(255,255,255,0.08);
        transform: translateY(-2px);
    }
    .ag-text { font-size: 0.65rem; color: rgba(255,255,255,0.55); font-weight: 400; transition: color 0.3s; }
    .ag-what { font-size: 0.55rem; color: rgba(255,255,255,0.25); margin-left: 0.2rem; transition: color 0.3s; }
    .ag:hover .ag-text { color: rgba(255,255,255,0.9); }
    .ag:hover .ag-what { color: rgba(255,255,255,0.5); }
</style>
"""

components.html(_hero_html + """

<div class="page">
    <div class="eyebrow">Multi-Agent AI Platform</div>
    <div class="title">Adaptive RAG</div>
    <div class="desc">
        Upload any document, ask any question in plain English.
        A smart supervisor picks the right AI expert — instantly.
    </div>
    <div style="font-size:0.7rem; color:rgba(255,255,255,0.4); max-width:480px; margin:0.6rem auto 2rem; line-height:1.6; letter-spacing:0.3px;">
        Powered by adaptive retrieval-augmented generation — your query is dynamically routed to the best-fit specialist agent, combining document understanding, live web search, code execution, and summarization in a single seamless conversation.
    </div>

    <div class="flow">
        <div class="flow-step">
            <div class="flow-icon">01</div>
            <div class="flow-label">Upload</div>
            <div class="flow-sub">your files</div>
        </div>
        <div class="flow-line"></div>
        <div class="flow-step">
            <div class="flow-icon">02</div>
            <div class="flow-label">Ask</div>
            <div class="flow-sub">any question</div>
        </div>
        <div class="flow-line"></div>
        <div class="flow-step">
            <div class="flow-icon">03</div>
            <div class="flow-label">Route</div>
            <div class="flow-sub">to best agent</div>
        </div>
        <div class="flow-line"></div>
        <div class="flow-step">
            <div class="flow-icon">04</div>
            <div class="flow-label">Answer</div>
            <div class="flow-sub">clear response</div>
        </div>
    </div>

    <div class="agents-title">5 Specialists behind the scenes</div>
    <div class="agents">
        <div class="ag">
            <span class="ag-text">Document</span>
            <span class="ag-what">· reads your PDFs</span>
        </div>
        <div class="ag">
            <span class="ag-text">Web Search</span>
            <span class="ag-what">· live internet</span>
        </div>
        <div class="ag">
            <span class="ag-text">Code</span>
            <span class="ag-what">· write & debug</span>
        </div>
        <div class="ag">
            <span class="ag-text">Summarizer</span>
            <span class="ag-what">· key points</span>
        </div>
        <div class="ag">
            <span class="ag-text">General</span>
            <span class="ag-what">· anything else</span>
        </div>
    </div>
</div>
""", height=560)

# ─── Get Started ────────────────────────────────────────────────────
mode = st.session_state.auth_mode

if mode is None:
    st.markdown("""
    <div style="text-align:center; margin: 1.5rem 0 1rem;">
        <span style="font-size:1.3rem; color:#ffffff; font-weight:700;">Get Started</span><br>
        <span style="font-size:0.85rem; color:rgba(255,255,255,0.4); font-weight:300;">
            Jump right in — it only takes a moment
        </span>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="small")
    with col1:
        if st.button("I have an account", use_container_width=True):
            st.session_state.auth_mode = "login"
            st.rerun()
    with col2:
        if st.button("I'm new here", use_container_width=True):
            st.session_state.auth_mode = "signup"
            st.rerun()

elif mode == "login":
    st.markdown("""
    <div style="text-align:center; margin: 0.5rem 0 1rem;">
        <span style="font-size:1.2rem; color:#ffffff; font-weight:600;">Welcome back</span><br>
        <span style="font-size:0.8rem; color:rgba(255,255,255,0.35);">Enter your credentials to continue</span>
    </div>
    """, unsafe_allow_html=True)

    with st.form("login_form"):
        username = st.text_input("Username", placeholder="your username")
        password = st.text_input("Password", type="password", placeholder="your password")
        submit = st.form_submit_button("Login", use_container_width=True)
        if submit:
            if not username or not password:
                st.error("Please fill in all fields.")
            elif login_user(username, password):
                st.session_state["authenticated"] = True
                st.session_state["username"] = username
                st.switch_page("pages/chat.py")
            else:
                st.error("Invalid credentials.")

    if st.button("← Back"):
        st.session_state.auth_mode = None
        st.rerun()

elif mode == "signup":
    st.markdown("""
    <div style="text-align:center; margin: 0.5rem 0 1rem;">
        <span style="font-size:1.2rem; color:#ffffff; font-weight:600;">Create your account</span><br>
        <span style="font-size:0.8rem; color:rgba(255,255,255,0.35);">Takes about 10 seconds</span>
    </div>
    """, unsafe_allow_html=True)

    with st.form("signup_form"):
        new_username = st.text_input("Username", placeholder="pick a username")
        new_password = st.text_input("Password", type="password", placeholder="min 4 characters")
        confirm_password = st.text_input("Confirm Password", type="password", placeholder="re-enter password")
        signup = st.form_submit_button("Create Account", use_container_width=True)
        if signup:
            if not new_username or not new_password:
                st.error("Please fill in all fields.")
            elif len(new_password) < 4:
                st.error("Password must be at least 4 characters.")
            elif new_password != confirm_password:
                st.error("Passwords don't match.")
            elif create_user(new_username, new_password):
                st.session_state["authenticated"] = True
                st.session_state["username"] = new_username
                st.switch_page("pages/chat.py")
            else:
                st.error("Username already taken.")

    if st.button("← Back"):
        st.session_state.auth_mode = None
        st.rerun()
