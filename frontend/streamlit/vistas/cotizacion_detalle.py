import streamlit as st
from utils.db import get_db
from components.kpi_cards import alert, estado_badge, metrica_card, pagina_header
from theme import load_theme
from utils.formato import clp


def _obtener_detalle_cotizacion(db, id_cotizacion):
    """Obtiene la cotización completa con cliente, tatuaje, tatuador, pagos y citas."""
    with db.cursor() as cur:
        cur.execute(
            """
            SELECT
                c.id_cotizacion,
                c.id_cliente,
                cli.nombre AS cliente_nombre,
                cli.apellido AS cliente_apellido,
                cli.telefono,
                cli.correo,
                cli.instagram,
                cli.ciudad,
                c.id_tatuaje,
                t.estilo,
                t.categoria,
                t.zona_cuerpo,
                t.tamano,
                c.id_tatuador,
                u.nombre AS tatuador_nombre,
                c.monto_cotizado,
                c.estado_caja,
                c.observaciones,
                c.resultado_encuesta,
                c.created_at AS fecha_cotizacion
            FROM public.cotizaciones c
            LEFT JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
            LEFT JOIN public.tatuajes t ON c.id_tatuaje = t.id_tatuaje
            LEFT JOIN public.usuarios u ON c.id_tatuador = u.id_usuario
            WHERE c.id_cotizacion = %s
            """,
            (id_cotizacion,),
        )
        return cur.fetchone()


def _obtener_pagos_cotizacion(db, id_cotizacion):
    with db.cursor() as cur:
        cur.execute(
            """
            SELECT p.fecha_pago, p.tipo_pago, p.monto
            FROM public.pagos p
            WHERE p.id_cotizacion = %s
            ORDER BY p.fecha_pago DESC
            """,
            (id_cotizacion,),
        )
        return cur.fetchall()


def _obtener_citas_cotizacion(db, id_cotizacion):
    with db.cursor() as cur:
        cur.execute(
            """
            SELECT ci.fecha_cita, ci.hora_bloque, ci.estado_cita
            FROM public.citas ci
            WHERE ci.id_cotizacion = %s
            ORDER BY ci.fecha_cita DESC
            """,
            (id_cotizacion,),
        )
        return cur.fetchall()


def render():
    load_theme()

    if not st.session_state.get("access_token"):
        st.session_state.page = "acceso"
        st.rerun()

    user = st.session_state.get("user")
    if not user:
        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
        return

    id_cotizacion = st.session_state.get("cotizacion_seleccionada_id")
    if not id_cotizacion:
        alert("No se ha seleccionado ninguna cotización.", "warning")
        if st.button("Volver al listado", key="btn_volver_listado", type="secondary"):
            st.session_state.page = "cotizacion"
            st.rerun()
        return

    try:
        with get_db() as db:
            detalle = _obtener_detalle_cotizacion(db, id_cotizacion)
            # Validar que el tatuador solo vea sus propias cotizaciones
            user = st.session_state.get("user")
            if user and user.get("rol") == "tatuador":
                # El tatuador solo puede ver cotizaciones donde sea el id_tatuador
                if detalle and detalle.get("id_tatuador") != user.get("id_usuario"):
                    alert("No tienes permiso para ver este detalle de cotización.", "error")
                    st.session_state.page = "cotizacion"
                    st.rerun()
                    return
            pagos = _obtener_pagos_cotizacion(db, id_cotizacion) or []
            citas = _obtener_citas_cotizacion(db, id_cotizacion) or []
    except Exception as e:
        alert(str(e), "error")
        return

    if not detalle:
        alert("Cotización no encontrada.", "error")
        if st.button("Volver al listado", key="btn_volver_listado2", type="secondary"):
            st.session_state.page = "cotizacion"
            st.rerun()
        return

    # ============================================================
    # ENCABEZADO
    # ============================================================
    nombre_cliente = f"{detalle.get('cliente_nombre') or ''} {detalle.get('cliente_apellido') or ''}".strip() or "Sin cliente"
    responsable = detalle.get("tatuador_nombre") or "—"
    estado = detalle.get("estado_caja") or "—"
    monto_cotizado = detalle.get("monto_cotizado") or 0
    total_pagado = sum(p.get("monto", 0) for p in pagos) or 0
    saldo_pendiente = monto_cotizado - total_pagado

    col_header, col_btn_nueva = st.columns([3, 1], vertical_alignment="center")
    with col_header:
        pagina_header(
            f"Cotización {str(id_cotizacion)[:8]}...",
            f"Cliente: {nombre_cliente}  ·  Responsable: {responsable}",
        )
    with col_btn_nueva:
        if st.button("+ Nueva Cotización", key="btn_nueva_cotizacion_top_detalle", type="primary", width='stretch'):
            st.session_state.page = "cotizacion"
            st.session_state.cotizacion_paso = 1
            st.session_state.id_cliente = None
            st.session_state.id_tatuaje = None
            st.session_state.cliente_nombre = None
            st.session_state.id_cotizacion = None
            st.rerun()

    st.markdown(
        f"""
        <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:1rem;">
            <div>
                <div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;letter-spacing:0.05em;">Código Cotización</div>
                <div style="font-size:1.5rem;font-weight:700;color:#ffffff;">{str(id_cotizacion)[:8]}...</div>
            </div>
            <div style="text-align:right;">
                <div style="font-size:0.75rem;color:#8b949e;">Estado comercial</div>
                {estado_badge(estado)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ============================================================
    # TARJETAS KPI
    # ============================================================
    kpi_cols = st.columns(3)
    with kpi_cols[0]:
        metrica_card("Monto cotizado", clp(monto_cotizado), "Valor comprometido · no es caja")
    with kpi_cols[1]:
        metrica_card("Pagos recibidos", clp(total_pagado), "Suma de movimientos registrados")
    with kpi_cols[2]:
        metrica_card("Saldo pendiente", clp(saldo_pendiente), "Cotizado menos pagos recibidos")

    # ============================================================
    # INFORMACIÓN CLIENTE
    # ============================================================
    st.markdown(
        """
        <div class="premium-form-card">
            <div class="premium-form-header">
                <div class="premium-form-title">Información Cliente</div>
            </div>
            <div class="premium-card-body">
        """,
        unsafe_allow_html=True,
    )

    cli_cols = st.columns(2)
    with cli_cols[0]:
        st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Nombre</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:#ffffff;font-weight:600;margin-bottom:0.75rem;">{nombre_cliente}</div>', unsafe_allow_html=True)

        st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Teléfono</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:#ffffff;margin-bottom:0.75rem;">{detalle.get("telefono") or "—"}</div>', unsafe_allow_html=True)

        st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Correo</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:#ffffff;margin-bottom:0;">{detalle.get("correo") or "—"}</div>', unsafe_allow_html=True)

    with cli_cols[1]:
        st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Instagram</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:#ffffff;margin-bottom:0.75rem;">{detalle.get("instagram") or "—"}</div>', unsafe_allow_html=True)

        st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Ciudad</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:#ffffff;margin-bottom:0;">{detalle.get("ciudad") or "—"}</div>', unsafe_allow_html=True)

    st.markdown('</div></div>', unsafe_allow_html=True)

    # ============================================================
    # INFORMACIÓN TATUAJE
    # ============================================================
    st.markdown(
        """
        <div class="premium-form-card">
            <div class="premium-form-header">
                <div class="premium-form-title">Información Tatuaje</div>
            </div>
            <div class="premium-card-body">
        """,
        unsafe_allow_html=True,
    )

    tat_cols = st.columns(2)
    with tat_cols[0]:
        st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Estilo</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:#ffffff;font-weight:600;margin-bottom:0.75rem;">{detalle.get("estilo") or "—"}</div>', unsafe_allow_html=True)

        st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Zona cuerpo</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:#ffffff;margin-bottom:0;">{detalle.get("zona_cuerpo") or "—"}</div>', unsafe_allow_html=True)

    with tat_cols[1]:
        st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Categoría</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:#ffffff;margin-bottom:0.75rem;">{detalle.get("categoria") or "—"}</div>', unsafe_allow_html=True)

        st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Tamaño</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:#ffffff;margin-bottom:0;">{detalle.get("tamano") or "—"}</div>', unsafe_allow_html=True)

    st.markdown('</div></div>', unsafe_allow_html=True)

    # ============================================================
    # HISTORIAL DE PAGOS
    # ============================================================
    st.markdown(
        """
        <div class="premium-form-card">
            <div class="premium-form-header">
                <div class="premium-form-title">Historial de Pagos</div>
            </div>
            <div class="premium-card-body">
        """,
        unsafe_allow_html=True,
    )

    if pagos:
        for p in pagos:
            fecha_pago = p.get("fecha_pago")
            if isinstance(fecha_pago, str):
                fecha_str = fecha_pago[:16]
            else:
                fecha_str = str(fecha_pago)[:16]
            tipo_pago = p.get("tipo_pago") or "—"
            monto = p.get("monto") or 0

            st.markdown(
                f"""
                <div style="display:flex;justify-content:space-between;align-items:center;padding:0.75rem 0;border-bottom:1px solid rgba(255,255,255,0.08);">
                    <div>
                        <div style="font-weight:600;color:#ffffff;">{fecha_str}</div>
                        <div style="color:#8b949e;font-size:0.8rem;">{tipo_pago}</div>
                    </div>
                    <div style="color:#ffffff;font-weight:600;">{clp(monto)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.info("No hay pagos registrados para esta cotización.")

    st.markdown('</div></div>', unsafe_allow_html=True)

    # ============================================================
    # HISTORIAL DE CITAS
    # ============================================================
    st.markdown(
        """
        <div class="premium-form-card">
            <div class="premium-form-header">
                <div class="premium-form-title">Historial de Citas</div>
            </div>
            <div class="premium-card-body">
        """,
        unsafe_allow_html=True,
    )

    if citas:
        for c in citas:
            fecha_cita = c.get("fecha_cita")
            if isinstance(fecha_cita, str):
                fecha_str = fecha_cita[:10]
            else:
                fecha_str = str(fecha_cita)[:10]
            hora = c.get("hora_bloque") or "—"
            if isinstance(hora, str) and len(hora) > 5:
                hora = hora[:5]
            estado_cita = c.get("estado_cita") or "—"

            color_cita = {
                "Agendada": "#58a6ff",
                "Reagendada": "#d29922",
                "Cancelada": "#e50914",
                "Atendida": "#00d084",
            }.get(estado_cita, "#8b949e")

            st.markdown(
                f"""
                <div style="display:flex;justify-content:space-between;align-items:center;padding:0.75rem 0;border-bottom:1px solid rgba(255,255,255,0.08);">
                    <div>
                        <div style="font-weight:600;color:#ffffff;">{fecha_str} {hora}</div>
                        <div style="color:#8b949e;font-size:0.8rem;">{estado_cita}</div>
                    </div>
                    <div style="background:{color_cita};color:#000;border-radius:4px;padding:0.15rem 0.5rem;font-size:0.7rem;font-weight:600;">{estado_cita}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.info("No hay citas registradas para esta cotización.")

    st.markdown('</div></div>', unsafe_allow_html=True)

    # ============================================================
    # BOTONES PRINCIPALES
    # ============================================================
    st.markdown('<div style="margin-top:1rem;"></div>', unsafe_allow_html=True)

    btn_cols = st.columns(4)
    with btn_cols[0]:
        if st.button("Registrar Pago", key="btn_registrar_pago_detalle", type="primary", width='stretch'):
            st.session_state.id_cotizacion = id_cotizacion
            st.session_state.page = "cotizacion"
            st.rerun()
    with btn_cols[1]:
        if st.button("Agendar Sesión", key="btn_agendar_sesion_detalle", type="secondary", width='stretch'):
            st.session_state.page = "agenda"
            st.session_state.id_cotizacion_para_agenda = id_cotizacion
            st.rerun()
    with btn_cols[2]:
        if st.button("Reagendar", key="btn_reagendar_detalle", type="secondary", width='stretch'):
            st.session_state.page = "agenda"
            st.session_state.id_cotizacion_para_agenda = id_cotizacion
            st.rerun()
    with btn_cols[3]:
        if st.button("Cancelar Cotización", key="btn_cancelar_cotizacion_detalle", type="secondary", width='stretch'):
            st.session_state.page = "cotizacion_cancelar"
            st.session_state.cotizacion_seleccionada_id = id_cotizacion
            st.rerun()


if __name__ == "__main__":
    render()
