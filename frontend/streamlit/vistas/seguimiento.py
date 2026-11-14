import streamlit as st
import urllib.parse
from utils.db import get_db
from utils.session import is_dueno, is_tatuador
from components.kpi_cards import panel_title, alert, pagina_header, kpi_card, estado_badge
from theme import load_theme
from app.services import dashboard as dash_svc


def render():
    load_theme()

    user = st.session_state.get("user")
    if not user:
        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
        return

    pagina_header(
        "Seguimientos Pendientes",
        "Gestión manual de cotizaciones sin abono, recordatorios y encuestas por WhatsApp.",
    )

    try:
        with get_db() as db:
            datos = dash_svc.obtener_seguimientos(db, user)
    except Exception as e:
        alert(str(e), "error")
        return

    cots = datos.get("cotizaciones_sin_abono", [])
    recs = datos.get("recordatorios_manana", [])
    encs = datos.get("encuestas_pendientes", [])

    # Estado para cierre de tarea
    if "cerrar_id" not in st.session_state:
        st.session_state.cerrar_id = None
    if "cerrar_tipo" not in st.session_state:
        st.session_state.cerrar_tipo = None
    if "cerrar_motivo" not in st.session_state:
        st.session_state.cerrar_motivo = ""

    # ============================================================
    # KPIs arriba
    # ============================================================
    k1, k2, k3 = st.columns(3)
    with k1:
        kpi_card("Cotizaciones sin abono (+3 días)", str(len(cots)))
    with k2:
        kpi_card("Recordatorios mañana", str(len(recs)))
    with k3:
        kpi_card("Encuestas pendientes", str(len(encs)))

    st.markdown('<hr class="divider">', unsafe_allow_html=True)

    def whatsapp_link(telefono, texto):
        if not telefono:
            return ""
        texto_cod = urllib.parse.quote(texto)
        return f'<a href="https://wa.me/{telefono}?text={texto_cod}" target="_blank" style="color:#e50914; text-decoration:none; font-weight:600;">📱</a>'

    # ============================================================
    # Panel de cierre (único, se muestra cuando se pulsa Cerrar)
    # ============================================================
    if st.session_state.cerrar_id:
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        panel_title("Cerrar tarea")

        col_m, col_conf, col_cancel = st.columns([2, 1, 1])
        with col_m:
            st.selectbox("Motivo de cierre", ["", "No responde", "No interesa", "Cotización cerrada", "Otro"],
                         key="cerrar_motivo_select", width='stretch')
        with col_conf:
            if st.button("Confirmar cierre", key="btn_confirar_cierre", type="primary", width='stretch'):
                st.session_state.cerrar_id = None
                st.session_state.cerrar_tipo = None
                st.session_state.cerrar_motivo = ""
                st.rerun()
        with col_cancel:
            if st.button("Cancelar", key="btn_cancelar_cierre", type="secondary", width='stretch'):
                st.session_state.cerrar_id = None
                st.session_state.cerrar_tipo = None
                st.session_state.cerrar_motivo = ""
                st.rerun()

        st.markdown('<hr class="divider">', unsafe_allow_html=True)

    # ============================================================
    # 1. REACTIVACIONES
    # ============================================================
    panel_title("Reactivaciones")

    if cots:
        # Encabezados de columna
        h_cli, h_cot, h_est, h_mon, h_sal, h_dias, h_wa, h_env, h_cerr = st.columns(
            [1.8, 1, 1.2, 1.1, 1.1, 0.9, 0.7, 0.8, 0.9]
        )
        with h_cli:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Cliente</div>', unsafe_allow_html=True)
        with h_cot:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Cotización</div>', unsafe_allow_html=True)
        with h_est:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Estado comercial</div>', unsafe_allow_html=True)
        with h_mon:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Monto cotizado</div>', unsafe_allow_html=True)
        with h_sal:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Saldo pendiente</div>', unsafe_allow_html=True)
        with h_dias:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Días sin movimiento</div>', unsafe_allow_html=True)
        with h_wa:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">WhatsApp</div>', unsafe_allow_html=True)
        with h_env:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Enviado</div>', unsafe_allow_html=True)
        with h_cerr:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Cerrar</div>', unsafe_allow_html=True)

        st.markdown('<div style="margin-top:0.5rem;"></div>', unsafe_allow_html=True)

        for c in cots:
            nombre = c.get("cliente_nombre", "")
            apellido = c.get("cliente_apellido", "")
            telefono = c.get("telefono", "")
            id_cot = c.get("id_cotizacion", "")
            monto = c.get("monto_cotizado", 0)
            estado = c.get("estado_caja", "")
            dias = c.get("dias_sin_abono", 0)
            saldo = monto

            texto = f"Hola {nombre} {apellido}, te contactamos desde Juampa Tattoo. Tu cotización de ${monto:,.0f} sigue sin abono ({dias} días). ¿Deseas continuar con la reserva?"
            link = whatsapp_link(telefono, texto)

            # Fila de trabajo
            col_cli, col_cot, col_est, col_mon, col_sal, col_dias, col_wa, col_env, col_cerr = st.columns(
                [1.8, 1, 1.2, 1.1, 1.1, 0.9, 0.7, 0.8, 0.9]
            )

            with col_cli:
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">{nombre} {apellido}</div>', unsafe_allow_html=True)
            with col_cot:
                st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;">C-{str(id_cot)[:8]}</div>', unsafe_allow_html=True)
            with col_est:
                st.markdown(estado_badge(estado), unsafe_allow_html=True)
            with col_mon:
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">${monto:,.0f}</div>', unsafe_allow_html=True)
            with col_sal:
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">${saldo:,.0f}</div>', unsafe_allow_html=True)
            with col_dias:
                st.markdown(f'<div style="color:#a1a1aa;font-size:0.8rem;">{dias}</div>', unsafe_allow_html=True)
            with col_wa:
                st.markdown(link, unsafe_allow_html=True)
            with col_env:
                st.checkbox("Enviado", key=f"env_{id_cot}", label_visibility="collapsed")
            with col_cerr:
                if st.button("❌", key=f"cerrar_{id_cot}", width='stretch'):
                    st.session_state.cerrar_id = id_cot
                    st.session_state.cerrar_tipo = "reaccion"
                    st.rerun()

        st.markdown('<hr class="divider">', unsafe_allow_html=True)
    else:
        st.markdown(
            '<div class="estado-vacio"><p>Sin reactivaciones pendientes.</p></div>',
            unsafe_allow_html=True,
        )

    # ============================================================
    # 2. RECORDATORIOS DE CITA
    # ============================================================
    panel_title("Recordatorios de Cita")

    if recs:
        # Encabezados de columna
        h_cli, h_cot, h_fec, h_blo, h_res, h_wa, h_env, h_cerr = st.columns(
            [1.8, 1, 1.2, 0.9, 1, 0.7, 0.8, 0.9]
        )
        with h_cli:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Cliente</div>', unsafe_allow_html=True)
        with h_cot:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Cotización</div>', unsafe_allow_html=True)
        with h_fec:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Fecha</div>', unsafe_allow_html=True)
        with h_blo:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Bloque</div>', unsafe_allow_html=True)
        with h_res:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Responsable</div>', unsafe_allow_html=True)
        with h_wa:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">WhatsApp</div>', unsafe_allow_html=True)
        with h_env:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Enviado</div>', unsafe_allow_html=True)
        with h_cerr:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Cerrar</div>', unsafe_allow_html=True)

        st.markdown('<div style="margin-top:0.5rem;"></div>', unsafe_allow_html=True)

        for r in recs:
            nombre = r.get("cliente_nombre", "")
            apellido = r.get("cliente_apellido", "")
            telefono = r.get("telefono", "")
            id_cot = r.get("id_cotizacion", "")
            monto = r.get("monto_cotizado", 0)
            fecha_gen = str(r.get("fecha_generacion", ""))[:10] if r.get("fecha_generacion") else "—"

            texto = f"Hola {nombre} {apellido}, recordatorio de Juampa Tattoo: tienes una cita agendada para mañana por ${monto:,.0f}. ¿Confirmas asistencia?"
            link = whatsapp_link(telefono, texto)

            col_cli, col_cot, col_fec, col_blo, col_res, col_wa, col_env, col_cerr = st.columns(
                [1.8, 1, 1.2, 0.9, 1, 0.7, 0.8, 0.9]
            )

            with col_cli:
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">{nombre} {apellido}</div>', unsafe_allow_html=True)
            with col_cot:
                st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;">C-{str(id_cot)[:8]}</div>', unsafe_allow_html=True)
            with col_fec:
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">{fecha_gen}</div>', unsafe_allow_html=True)
            with col_blo:
                st.markdown('<div style="color:#a1a1aa;font-size:0.8rem;">—</div>', unsafe_allow_html=True)
            with col_res:
                st.markdown('<div style="color:#a1a1aa;font-size:0.8rem;">—</div>', unsafe_allow_html=True)
            with col_wa:
                st.markdown(link, unsafe_allow_html=True)
            with col_env:
                st.checkbox("Enviado", key=f"env_rec_{id_cot}", label_visibility="collapsed")
            with col_cerr:
                if st.button("❌", key=f"cerrar_rec_{id_cot}", width='stretch'):
                    st.session_state.cerrar_id = id_cot
                    st.session_state.cerrar_tipo = "recordatorio"
                    st.rerun()

        st.markdown('<hr class="divider">', unsafe_allow_html=True)
    else:
        st.markdown(
            '<div class="estado-vacio"><p>Sin recordatorios para mañana.</p></div>',
            unsafe_allow_html=True,
        )

    # ============================================================
    # 3. ENCUESTAS DE SATISFACCIÓN
    # ============================================================
    panel_title("Encuestas de Satisfacción")

    if encs:
        # Encabezados de columna
        h_cli, h_cot, h_fec, h_res, h_wa, h_env, h_cerr = st.columns(
            [1.8, 1, 1.2, 1, 0.7, 0.8, 0.9]
        )
        with h_cli:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Cliente</div>', unsafe_allow_html=True)
        with h_cot:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Cotización</div>', unsafe_allow_html=True)
        with h_fec:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Fecha finalización</div>', unsafe_allow_html=True)
        with h_res:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Resultado encuesta</div>', unsafe_allow_html=True)
        with h_wa:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">WhatsApp</div>', unsafe_allow_html=True)
        with h_env:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Enviado</div>', unsafe_allow_html=True)
        with h_cerr:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Cerrar</div>', unsafe_allow_html=True)

        st.markdown('<div style="margin-top:0.5rem;"></div>', unsafe_allow_html=True)

        for e in encs:
            nombre = e.get("cliente_nombre", "")
            apellido = e.get("cliente_apellido", "")
            telefono = e.get("telefono", "")
            id_cot = e.get("id_cotizacion", "")
            monto = e.get("monto_cotizado", 0)
            fecha_gen = str(e.get("fecha_generacion", ""))[:10] if e.get("fecha_generacion") else "—"

            texto = f"Hola {nombre} {apellido}, desde Juampa Tattoo te invitamos a calificar tu experiencia (1-5) sobre tu cotización de ${monto:,.0f}."
            link = whatsapp_link(telefono, texto)

            col_cli, col_cot, col_fec, col_res, col_wa, col_env, col_cerr = st.columns(
                [1.8, 1, 1.2, 1, 0.7, 0.8, 0.9]
            )

            with col_cli:
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">{nombre} {apellido}</div>', unsafe_allow_html=True)
            with col_cot:
                st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;">C-{str(id_cot)[:8]}</div>', unsafe_allow_html=True)
            with col_fec:
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">{fecha_gen}</div>', unsafe_allow_html=True)
            with col_res:
                st.markdown('<div style="color:#a1a1aa;font-size:0.8rem;">—</div>', unsafe_allow_html=True)
            with col_wa:
                st.markdown(link, unsafe_allow_html=True)
            with col_env:
                st.checkbox("Enviado", key=f"env_enc_{id_cot}", label_visibility="collapsed")
            with col_cerr:
                if st.button("❌", key=f"cerrar_enc_{id_cot}", width='stretch'):
                    st.session_state.cerrar_id = id_cot
                    st.session_state.cerrar_tipo = "encuesta"
                    st.rerun()

        st.markdown('<hr class="divider">', unsafe_allow_html=True)
    else:
        st.markdown(
            '<div class="estado-vacio"><p>Sin encuestas pendientes.</p></div>',
            unsafe_allow_html=True,
        )

    if not cots and not recs and not encs:
        st.markdown(
            '<div class="estado-vacio"><p>No hay seguimientos pendientes.</p></div>',
            unsafe_allow_html=True,
        )
