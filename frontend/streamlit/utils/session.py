import streamlit as st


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


def logout():
    st.session_state.access_token = None
    st.session_state.user = None
    st.session_state.page = "acceso"
    st.rerun()


def is_dueno():
    return st.session_state.user and st.session_state.user.get("rol") == "dueno"


def is_tatuador():
    return st.session_state.user and st.session_state.user.get("rol") == "tatuador"