import streamlit as st
from utils.db import get_db


def init_session():
    if "access_token" not in st.session_state:
        st.session_state.access_token = None
    if "user" not in st.session_state:
        st.session_state.user = None
    if "page" not in st.session_state:
        st.session_state.page = "acceso"


def login(token, rol, nombre=None, id_usuario=None):
    st.session_state.access_token = token
    st.session_state.user = {"rol": rol, "nombre": nombre, "id_usuario": id_usuario}
    _mapear_id_tatuador()


def _mapear_id_tatuador():
    """Mapea el id_usuario de Supabase al id_tatuador interno de la app.
    Esto asegura que ambos identificadores sean consistentes para la validación."""
    user = st.session_state.user
    if not user or not user.get("id_usuario") or user.get("rol") != "tatuador":
        return
    
    id_usuario = user.get("id_usuario")
    try:
        with get_db() as db, db.cursor() as cur:
            cur.execute(
                "SELECT id_tatuador FROM public.usuarios WHERE id_usuario = %s",
                (id_usuario,),
            )
            row = cur.fetchone()
            if row and row["id_tatuador"]:
                st.session_state["id_tatuador"] = row["id_tatuador"]
    except Exception:
        pass


def logout():
    st.session_state.access_token = None
    st.session_state.user = None
    st.session_state.page = "acceso"
    st.rerun()


def is_dueno():
    return st.session_state.user and st.session_state.user.get("rol") == "dueno"


def is_tatuador():
    return st.session_state.user and st.session_state.user.get("rol") == "tatuador"