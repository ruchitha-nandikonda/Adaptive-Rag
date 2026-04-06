"""
Simple in-memory authentication for the Streamlit app.
"""

import hashlib
import json
import os

AUTH_FILE = os.path.join(os.path.dirname(__file__), "..", "users.json")


def _load_users():
    if os.path.exists(AUTH_FILE):
        with open(AUTH_FILE, "r") as f:
            return json.load(f)
    return {}


def _save_users(users):
    with open(AUTH_FILE, "w") as f:
        json.dump(users, f, indent=2)


def _hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def create_user(username, password):
    """Create a new user. Returns True on success, False if user exists."""
    users = _load_users()
    if username in users:
        return False
    users[username] = {"password": _hash_password(password)}
    _save_users(users)
    return True


def login_user(username, password):
    """Authenticate a user. Returns True on success."""
    users = _load_users()
    if username not in users:
        return False
    return users[username]["password"] == _hash_password(password)


CHAT_DIR = os.path.join(os.path.dirname(__file__), "..", "chat_history")


def _user_chat_dir(username):
    safe_name = "".join(c if c.isalnum() else "_" for c in username)
    d = os.path.join(CHAT_DIR, safe_name)
    os.makedirs(d, exist_ok=True)
    return d


def save_chat_session(username, session_id, chat_history, agent_stats):
    """Save a single chat session."""
    if not chat_history:
        return
    title = chat_history[0]["text"][:50] if chat_history else "New chat"
    path = os.path.join(_user_chat_dir(username), f"{session_id}.json")
    with open(path, "w") as f:
        json.dump({"title": title, "chat_history": chat_history, "agent_stats": agent_stats}, f, indent=2)


def load_chat_session(username, session_id):
    """Load a specific chat session. Returns (chat_history, agent_stats)."""
    path = os.path.join(_user_chat_dir(username), f"{session_id}.json")
    if os.path.exists(path):
        with open(path, "r") as f:
            data = json.load(f)
        return data.get("chat_history", []), data.get("agent_stats", {})
    return [], {}


def list_chat_sessions(username):
    """List all sessions for a user. Returns [(session_id, title, timestamp)] sorted newest first."""
    d = _user_chat_dir(username)
    sessions = []
    for fname in os.listdir(d):
        if not fname.endswith(".json"):
            continue
        path = os.path.join(d, fname)
        try:
            with open(path, "r") as f:
                data = json.load(f)
            sid = fname[:-5]
            title = data.get("title", "Untitled")
            mtime = os.path.getmtime(path)
            sessions.append((sid, title, mtime))
        except (json.JSONDecodeError, OSError):
            continue
    sessions.sort(key=lambda x: x[2], reverse=True)
    return sessions


def delete_chat_session(username, session_id):
    """Delete a chat session."""
    path = os.path.join(_user_chat_dir(username), f"{session_id}.json")
    if os.path.exists(path):
        os.remove(path)


# Backwards-compatible wrappers
def save_chat_history(username, chat_history, agent_stats):
    save_chat_session(username, "default", chat_history, agent_stats)


def load_chat_history(username):
    return load_chat_session(username, "default")
