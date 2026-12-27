import base64
import json
import os
from pathlib import Path

from groq import Groq
from PIL import Image, ImageOps
import streamlit as st
import streamlit.components.v1 as components

BASE_DIR = Path(__file__).parent


def find_logo_path() -> Path | None:
    candidates = [
        BASE_DIR / "logo.png",
        BASE_DIR / "assets" / "logo.png",
        BASE_DIR / "logo.jpg",
        BASE_DIR / "logo.jpeg",
        BASE_DIR / "logo.webp",
        BASE_DIR / "assets" / "logo.jpg",
        BASE_DIR / "assets" / "logo.jpeg",
        BASE_DIR / "assets" / "logo.webp",
    ]
    for path in candidates:
        if path.exists():
            return path
    return None


def build_favicon_image(path: Path | None) -> Image.Image | str:
    if not path:
        return "💬"
    try:
        img = Image.open(path).convert("RGBA")
        w, h = img.size
        pad_x = int(w * 0.18)
        pad_y = int(h * 0.18)
        cropped = img.crop((pad_x, pad_y, w - pad_x, h - pad_y))
        return ImageOps.fit(cropped, (128, 128), method=Image.Resampling.LANCZOS)
    except Exception:
        return str(path)


def image_mime_type(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in {".jpg", ".jpeg"}:
        return "image/jpeg"
    if ext == ".webp":
        return "image/webp"
    return "image/png"


LOGO_PATH = find_logo_path()

st.set_page_config(
    page_title="WhatsApp Auto Ordering System",
    page_icon=build_favicon_image(LOGO_PATH),
    layout="wide",
)


def get_secret_or_env(key: str, default: str = "") -> str:
    env_val = os.getenv(key)
    if env_val:
        return str(env_val).strip()
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return default


# Populate GROQ_API_KEY in os.environ BEFORE importing config/database
groq_key = get_secret_or_env("GROQ_API_KEY", "")
if groq_key and not os.getenv("GROQ_API_KEY"):
    os.environ["GROQ_API_KEY"] = groq_key

import config  # noqa: E402,F401
import database  # noqa: E402,F401

st.markdown(
    """
    <style>
      header, footer, #MainMenu, [data-testid="stHeader"], [data-testid="stToolbar"],
      [data-testid="stDecoration"], [data-testid="stStatusWidget"] {
        display: none !important;
      }
      .stApp,
      [data-testid="stAppViewContainer"],
      [data-testid="stMain"],
      .block-container {
        background: #061411 !important;
        padding: 0 !important;
        margin: 0 !important;
        max-width: 100% !important;
      }
      [data-testid="stVerticalBlock"],
      [data-testid="stVerticalBlockBorderWrapper"],
      [data-testid="stMarkdownContainer"],
      [data-testid="stIFrame"],
      .element-container {
        gap: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        background: transparent !important;
      }
      iframe {
        display: block !important;
        border: none !important;
        margin: 0 !important;
        padding: 0 !important;
        width: 100% !important;
      }
      .brand-strip {
        position: absolute;
        top: 14px;
        left: 28px;
        z-index: 20;
        display: flex;
        align-items: center;
        gap: 10px;
        background: transparent !important;
        pointer-events: none;
      }  
      .brand-strip img {
        width: 38px;
        height: 38px;
        border-radius: 50%;
        object-fit: cover;
        display: block;
      }
      .brand-strip span {
        color: #e9edef;
        font-size: 13px;
        font-weight: 500;
        letter-spacing: 0.2px;
        font-family: system-ui, -apple-system, sans-serif;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

if LOGO_PATH:
    logo_b64 = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    logo_mime = image_mime_type(LOGO_PATH)
    logo_html = f'<img src="data:{logo_mime};base64,{logo_b64}" alt="Logo" />'
else:
    logo_html = '<span style="font-size:28px;">💬</span>'

st.markdown(
    f"""
    <div class="brand-strip">
      {logo_html}
      <span>WhatsApp Auto Ordering System</span>
    </div>
    """,
    unsafe_allow_html=True,
)


def load_ui_html() -> str:
    html = (BASE_DIR / "index.html").read_text(encoding="utf-8")

    menu_path = BASE_DIR / "menu.jpeg"
    if menu_path.exists():
        b64 = base64.b64encode(menu_path.read_bytes()).decode("ascii")
        html = html.replace("menu.jpeg", f"data:image/jpeg;base64,{b64}")

    backend_url = (
        get_secret_or_env("BACKEND_URL", "")
        or get_secret_or_env("API_BASE", "http://127.0.0.1:8000")
    ).rstrip("/")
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
components.html(ui_html, height=960, scrolling=False)
