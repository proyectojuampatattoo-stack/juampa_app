import streamlit as st
from pathlib import Path


_CSS_PATH = Path(__file__).parent / "style.css"


def load_theme():
    css = _CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)