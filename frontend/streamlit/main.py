import streamlit as st
from theme import load_theme
from components.sidebar import render_sidebar, render_navbar
from utils.session import init_session
from utils.db import get_db
from utils.vencimiento import ejecutar_vencimiento_si_corresponde
from vistas.acceso import render as render_acceso
from vistas.inicio import render as render_inicio
from vistas.cotizacion import render as render_cotizacion
from vistas.planilla import render as render_planilla
from vistas.reportes import render as render_reportes
from vistas.agenda import render as render_agenda
from vistas.clientes import render as render_clientes
from vistas.seguimiento import render as render_seguimiento
from vistas.usuarios import render as render_usuarios
from vistas.mi_cuenta import render as render_mi_cuenta


def main():
    st.set_page_config(page_title="Juampa Tattoo", page_icon="🖋️", layout="wide", initial_sidebar_state="expanded")

    init_session()
    load_theme()

    # Si no hay token, mostrar solo acceso y detener
    if not st.session_state.get("access_token"):
        st.session_state.page = "acceso"
        render_acceso()
        return

    # Si hay token pero la página sigue siendo "acceso", forzar a inicio
    if st.session_state.get("page") == "acceso":
        st.session_state.page = "inicio"

    render_sidebar()
    render_navbar()

    # Vencimiento automático de cotizaciones (solo dueño, una vez por sesión)
    n = ejecutar_vencimiento_si_corresponde(st.session_state, get_db, st.session_state.get("user") or {})
    if n > 0:
        st.toast(f"{n} cotización(es) vencida(s) cancelada(s) automáticamente.")

    page = st.session_state.get("page", "inicio")

    if page == "inicio":
        render_inicio()
    elif page == "cotizacion":
        render_cotizacion()
    elif page == "planilla":
        render_planilla()
    elif page == "reportes":
        render_reportes()
    elif page == "agenda":
        render_agenda()
    elif page == "clientes":
        render_clientes()
    elif page == "seguimiento":
        render_seguimiento()
    elif page == "usuarios":
        render_usuarios()
    elif page == "mi_cuenta":
        render_mi_cuenta()
    else:
        render_inicio()


if __name__ == "__main__":
    main()


