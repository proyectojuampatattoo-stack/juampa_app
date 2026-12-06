import streamlit as st
from theme import load_theme
from components.sidebar import render_sidebar, render_navbar
from utils.session import init_session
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

    # Forzar sidebar siempre visible y margen del contenido
    st.markdown(
        """
        <style>
        section[data-testid="stSidebar"],
        [data-testid="stSidebarCollapsedControl"],
        nav[data-testid="stSidebarNav"],
        .navbar {
            display: block !important;
            visibility: visible !important;
        }
        .navbar {
            display: flex !important;
        }
        section[data-testid="stSidebar"] {
            width: 280px !important;
            min-width: 280px !important;
            max-width: 280px !important;
            position: fixed !important;
            left: 0 !important;
            top: 0 !important;
            bottom: 0 !important;
            z-index: 1000 !important;
        }
        /* Ocultar el toggle cuando el sidebar está fijado en escritorio. */
        @media (min-width: 901px) {
            [data-testid="stSidebarCollapsedControl"] {
                display: none !important;
            }
        }


/* Cursor de máquina de tatuar para elementos interactivos */
button,
a[role="button"],
input[type="submit"],
select {
    cursor: url(data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxNiIgaGVpZ2h0PSIxNiIgdmlld0JveD0iMCAwIDE2IDE2Ij48cGF0aCBmaWxsPSIjQ0NDQ0NDIiBkPSJNMiAyaDR2MTJIMlYyeiIvPjxwYXRoIGZpbGw9IiNGRjJFNTQiIGQ9Ik0xMiAxMmgtNHYtOGg0djR6TTQgMTJIMnYtNGgydjR6Ii8+PC9zdmc+) !important;
    cursor: pointer !important;
}

        .main > div, .block-container {
            margin-left: 280px !important;
        }
        @media (max-width: 900px) {
            header {
                visibility: visible !important;
            }
            [data-testid="stSidebarCollapsedControl"],
            [data-testid="stSidebarCollapseButton"] {
                display: flex !important;
                visibility: visible !important;
                opacity: 1 !important;
                z-index: 1002 !important;
            }
            [data-testid="stSidebarCollapsedControl"] button,
            [data-testid="stSidebarCollapseButton"] button {
                color: var(--text-primary) !important;
                background: var(--surface-raised) !important;
                border: 1px solid var(--border-color) !important;
                border-radius: 8px !important;
            }
            section[data-testid="stSidebar"] {
                position: relative !important;
                left: auto !important;
                top: auto !important;
                bottom: auto !important;
                width: 100% !important;
                min-width: 0 !important;
                max-width: 100% !important;
                height: auto !important;
                max-height: 45vh !important;
            }
            section[data-testid="stSidebar"] > div {
                height: auto !important;
                max-height: 45vh !important;
                overflow-y: auto !important;
            }
            .main > div, .block-container {
                width: 100% !important;
                max-width: 100% !important;
                margin-left: 0 !important;
                box-sizing: border-box !important;
            }
        }
        @media (max-width: 640px) {
            .main > div, .block-container {
                padding-left: 0.75rem !important;
                padding-right: 0.75rem !important;
            }
            section[data-testid="stSidebar"] {
                max-height: 42vh !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    render_sidebar()
    render_navbar()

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


