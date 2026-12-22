import base64
import json
import os
from pathlib import Path

from groq import Groq
import streamlit as st
import streamlit.components.v1 as components

BASE_DIR = Path(__file__).parent
st.set_page_config(page_title="WhatsApp Ordering Sandbox", layout="wide")


def get_secret_or_env(key: str, default: str = "") -> str:
    env_val = os.getenv(key)
    if env_val:
        return env_val
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default


# Populate GROQ_API_KEY in os.environ BEFORE importing config/database
groq_key = get_secret_or_env("GROQ_API_KEY", "")
if groq_key and not os.getenv("GROQ_API_KEY"):
    os.environ["GROQ_API_KEY"] = groq_key

import config  # noqa: E402,F401
import database  # noqa: E402,F401

# Hide Streamlit chrome so the UI feels closer to your custom app
st.markdown(
    """
    <style>
      header, footer, #MainMenu { visibility: hidden; }
      .block-container { padding: 0 !important; max-width: 100% !important; }
    </style>
    """,
    unsafe_allow_html=True,
)


def load_ui_html() -> str:
    html = (BASE_DIR / "index.html").read_text(encoding="utf-8")

    menu_path = BASE_DIR / "menu.jpeg"
    if menu_path.exists():
        b64 = base64.b64encode(menu_path.read_bytes()).decode("ascii")
        html = html.replace("menu.jpeg", f"data:image/jpeg;base64,{b64}")

    backend_url = get_secret_or_env("BACKEND_URL", "http://127.0.0.1:8000")
    inject_script = f"<script>window.API_BASE = {json.dumps(backend_url)};</script>"

    if "</head>" in html:
        html = html.replace("</head>", inject_script + "</head>", 1)
    else:
        html = inject_script + html

    return html


def get_groq_client() -> Groq:
    api_key = get_secret_or_env("GROQ_API_KEY", "")
    return Groq(api_key=api_key)


if "last_reply" not in st.session_state:
    st.session_state.last_reply = ""

ui_html = load_ui_html()
components.html(ui_html, height=920, scrolling=False)