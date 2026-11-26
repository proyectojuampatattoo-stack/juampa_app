import streamlit as st
from utils.db import get_db
from utils.session import is_dueno
from components.kpi_cards import panel_title, alert, pagina_header
from theme import load_theme
from app.services import usuarios as usuarios_svc


def render():
    load_theme()

    user = st.session_state.get("user")
    if not user:
        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
        return

    if not is_dueno():
        alert("Solo el dueño puede gestionar usuarios.", "error")
        if st.button("Volver al Inicio", type="secondary", width='stretch'):
            st.session_state.page = "inicio"
            st.rerun()
        return

    pagina_header("Gestión de Usuarios")
    st.caption("Listar, activar y desactivar usuarios del sistema.")

    try:
        with get_db() as db:
            todos = usuarios_svc.listar_usuarios(db, user) or []
    except Exception as e:
        alert(str(e), "error")
        return

    # Separar tatuadores activos e inactivos para el panel de acciones
    tatuadores = [u for u in todos if u.get("rol") == "tatuador"]

    st.markdown('<hr class="divider">', unsafe_allow_html=True)
    panel_title("Tatuadores")
    st.markdown('<div style="background:#111827;border:1px solid rgba(255,255,255,0.08);border-radius:10px;padding:1.1rem 1.25rem;margin-bottom:0.5rem;">', unsafe_allow_html=True)

    if not tatuadores:
        st.info("No hay tatuadores registrados.")
    else:
        # Encabezados
        h_nombre, h_estado, h_accion = st.columns([2, 1, 1])
        with h_nombre:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Nombre</div>', unsafe_allow_html=True)
        with h_estado:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Estado</div>', unsafe_allow_html=True)
        with h_accion:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Acción</div>', unsafe_allow_html=True)

        st.markdown('<div style="margin-top:0.5rem;"></div>', unsafe_allow_html=True)

        for u in tatuadores:
            id_u = u.get("id_usuario")
            nombre = u.get("nombre", "—")
            correo = u.get("correo", "—")
            activo = u.get("activo", False)

            col_nom, col_est, col_acc = st.columns([2, 1, 1])
            with col_nom:
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">{nombre}</div>', unsafe_allow_html=True)
                st.markdown(f'<div style="color:#a1a1aa;font-size:0.7rem;">{correo}</div>', unsafe_allow_html=True)
            with col_est:
                estado_texto = "Activo" if activo else "Inactivo"
                estado_color = "#00d084" if activo else "#e50914"
                st.markdown(f'<div style="color:{estado_color};font-size:0.8rem;font-weight:600;">{estado_texto}</div>', unsafe_allow_html=True)
            with col_acc:
                if st.button("Enviar enlace de clave", key=f"enlace_{id_u}", width="stretch", type="secondary"):
                    from utils.auth import enviar_recuperacion_clave
                    success, message = enviar_recuperacion_clave(u["correo"])
                    if success:
                        alert(message, "success")
                    else:
                        alert(message, "error")
                if activo:
                    if st.button("Desactivar", key=f"desactivar_{id_u}", width='stretch', type="secondary"):
                        try:
                            with get_db() as db:
                                usuarios_svc.activar_desactivar(db, id_u, user)
                            st.rerun()
                        except Exception as e:
                            alert(str(e), "error")
                else:
                    if st.button("Activar", key=f"activar_{id_u}", width='stretch', type="secondary"):
                        try:
                            with get_db() as db:
                                usuarios_svc.activar_desactivar(db, id_u, user)
                            st.rerun()
                        except Exception as e:
                            alert(str(e), "error")

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<hr class="divider">', unsafe_allow_html=True)
    panel_title("Todos los Usuarios")
    st.markdown('<div style="background:#111827;border:1px solid rgba(255,255,255,0.08);border-radius:10px;padding:1.1rem 1.25rem;margin-bottom:0.5rem;">', unsafe_allow_html=True)

    if not todos:
        st.info("Sin usuarios registrados.")
    else:
        filas = []
        for u in todos:
            filas.append({
                "Nombre": u.get("nombre", "—"),
                "Correo": u.get("correo", "—"),
                "Rol": u.get("rol", "—"),
                "Estado": "Activo" if u.get("activo") else "Inactivo",
            })
        from components.tables import render_tabla_estilizada
        render_tabla_estilizada(filas, key="tabla_usuarios")
    st.markdown('</div>', unsafe_allow_html=True)
