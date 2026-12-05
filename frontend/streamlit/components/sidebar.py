import base64
import streamlit as st
from pathlib import Path
from utils.session import logout, is_dueno, is_tatuador
from utils.navigation import reset_module_view


def _logo_base64():
    """Lee logo_jumpa.png y devuelve su data URL en base64 para embeber en HTML."""
    logo_path = Path(__file__).resolve().parents[2] / "logo_jumpa.png"
    if not logo_path.exists():
        return None
    b64 = base64.b64encode(logo_path.read_bytes()).decode()
    return f"data:image/png;base64,{b64}"


def render_sidebar():
    logo_src = _logo_base64()
    logo_html = (
        f'<img src="{logo_src}" alt="Logo" style="width:48px;height:48px;aspect-ratio: 1 / 1;object-fit: contain;padding: 4px;background: #ffffff;border-radius: 10px;display:block;">'
        if logo_src
        else '<div style="width:30px;height:30px;border-radius:6px;background:#ff2d55;display:flex;align-items:center;justify-content:center;font-size:1.25rem;color:#000;font-weight:700;">JT</div>'
    )

    with st.sidebar:
        # Logo y marca (siempre visibles)
        st.markdown(
            f"""
            <div class="premium-shell">
                <div class="premium-header">
                    <div class="premium-logo">
                        {logo_html}
                    </div>
                    <div class="premium-brand">
                        <div class="premium-brand-name">JUAMPA TATTOO</div>
                        <div class="premium-brand-sub">ESTUDIO / GESTIÓN</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.session_state.get("access_token") and st.session_state.user:
            nombre = st.session_state.user.get("nombre", "Usuario")

            st.markdown(
                f"""
                <div class="premium-user">
                    <div class="premium-user-name">{nombre.title()}</div>
                </div>
                <div class="premium-divider"></div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown('<div class="premium-nav">', unsafe_allow_html=True)

            rol = st.session_state.user.get("rol", "")

            items = [
                ("inicio", "Inicio"),
                ("cotizacion", "Cotizaciones"),
                ("agenda", "Agenda"),
                ("clientes", "Clientes"),
                ("seguimiento", "Seguimiento"),
            ]
            if rol == "dueno":
                items.append(("planilla", "Importación"))
                items.append(("reportes", "Reportes"))
                items.append(("usuarios", "Usuarios"))
            items.append(("mi_cuenta", "Mi cuenta"))

            for page_key, label in items:
                is_active = st.session_state.get("page") == page_key
                if st.button(
                    label,
                    key=f"nav_{page_key}",
                    width='stretch',
                    type="primary" if is_active else "secondary",
                ):
                    reset_module_view(page_key)
                    st.rerun()

            st.markdown('</div>', unsafe_allow_html=True)

            if st.button("Cerrar Sesión", key="nav_logout", width='stretch', type="primary"):
                logout()

        st.markdown('</div>', unsafe_allow_html=True)


def render_navbar():
    logo_src = _logo_base64()
    logo_html = (
        f'<img src="{logo_src}" class="premium-navbar-img" alt="Logo" style="width:30px;height:30px;object-fit:contain;border-radius:6px;">'
        if logo_src
        else '<div class="premium-navbar-img" style="width:30px;height:30px;border-radius:6px;background:#ff2d55;display:flex;align-items:center;justify-content:center;font-size:1rem;color:#000;font-weight:700;">JT</div>'
    )

    rol_raw = st.session_state.user.get("rol", "dueno")
    rol_display = "Dueño" if str(rol_raw).lower() == "dueno" else str(rol_raw).capitalize()

    st.markdown(
        f"""
        <div class="premium-navbar">
            <div class="premium-navbar-brand">
                {logo_html}
                <div class="premium-navbar-text">Juampa Tattoo</div>
            </div>
            <div class="premium-navbar-user">{rol_display}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
