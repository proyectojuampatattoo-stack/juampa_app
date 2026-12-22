import base64
import io
from pathlib import Path
from PIL import Image
import streamlit as st

_CSS_PATH = Path(__file__).parent / "style.css"
_CURSOR_PATH = Path(__file__).resolve().parents[3] / "cursor-tatuaje.png"


def _cargar_cursor_base64(size=(32, 32)):
    try:
        if not _CURSOR_PATH.exists():
            return None, f"No se encontró {_CURSOR_PATH}"
        with Image.open(_CURSOR_PATH) as img:
            img = img.convert("RGBA").resize(size, Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            return f"data:image/png;base64,{b64}", None
    except Exception as e:
        return None, str(e)


def load_theme():
    css = _CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

    cursor_url, err = _cargar_cursor_base64((32, 32))
    if err:
        st.warning(f"Cursor personalizado no cargado: {err}")
        return

    st.markdown(
        f"""
        <style>
        html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"], [data-testid="stSidebar"] {{
            cursor: url("{cursor_url}") 0 0, default !important;
        }}
        button, a, [role="button"], input[type="submit"], select, summary,
        [data-testid="stButton"] button,
        [data-testid="stFormSubmitButton"] button,
        [data-testid="stDownloadButton"] button,
        [data-testid="baseButton-primary"],
        [data-testid="baseButton-secondary"] {{
            cursor: url("{cursor_url}") 0 0, pointer !important;
        }}
        input[type="text"], input[type="password"], input[type="number"], input[type="search"], textarea {{
            cursor: text !important;
        }}
        [data-baseweb="popover"] * {{
            cursor: auto !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
