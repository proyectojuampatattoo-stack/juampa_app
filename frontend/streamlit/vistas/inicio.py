import html

import streamlit as st

from utils.db import get_db
from utils.session import is_dueno, is_tatuador
from utils.formato import clp, pct, fecha_larga, hora_corta, hoy_chile
from components.kpi_cards import kpi_card, panel_title, alert
from components.tables import render_tabla_estilizada
from app.services import dashboard as dash


COLOR_TEXTO = "#ffffff"
COLOR_SUAVE = "#9aa0a6"
COLOR_PISTA = "rgba(255,255,255,0.08)"
COLOR_COTIZADO = "#e50914"
COLOR_RECIBIDO = "#d9d9d9"


def _titulo(texto):
    st.markdown(
        f'<h1 class="page-title">{texto}</h1>',
        unsafe_allow_html=True,
    )


def _subtitulo(texto):
    st.markdown(
        f'<p class="page-subtitle">{texto}</p>',
        unsafe_allow_html=True,
    )


def _boton_nueva_cotizacion():
    if st.button("+ Nueva cotización", key="btn_nueva_cotizacion_home", type="primary"):
        st.session_state.page = "cotizacion"
        st.session_state.cotizacion_estado = "crear"
        st.session_state.cotizacion_paso = 1
        st.rerun()


def _tabla_sesiones(sesiones):
    if not sesiones:
        st.caption("No hay sesiones agendadas.")
        return
    filas = []
    for s in sesiones:
        cliente = f'{s.get("cliente_nombre") or ""} {s.get("cliente_apellido") or ""}'.strip()
        filas.append(
            {
                "Fecha": fecha_larga(s["fecha_cita"]),
                "Hora": hora_corta(s["hora_bloque"]),
                "Cliente / sesión": cliente,
                "Responsable": s.get("responsable_nombre") or "—",
                "Estado de la cita": s["estado_cita"],
            }
        )
    render_tabla_estilizada(filas, key="tabla_proximas_sesiones")


def _fila_resumen(etiqueta, cantidad):
    return (
        f'<div style="display:flex;justify-content:space-between;padding:10px 0;'
        f'border-bottom:1px solid {COLOR_PISTA};color:{COLOR_TEXTO};">'
        f'<span>{html.escape(etiqueta)}</span>'
        f'<span style="font-weight:700;">{cantidad}</span></div>'
    )


def _barras_por_estilo(filas):
    if not filas:
        return '<p style="color:#9aa0a6;">Aún no hay cotizaciones registradas.</p>'
    maximo = max(f["total_cotizado"] for f in filas) or 1
    partes = [
        f'<div style="display:flex;gap:18px;margin-bottom:14px;color:{COLOR_SUAVE};font-size:.85rem;">'
        f'<span><span style="color:{COLOR_COTIZADO};">▰</span> Cotizado</span>'
        f'<span><span style="color:{COLOR_RECIBIDO};">▰</span> Recibido</span></div>'
    ]
    for f in filas:
        w1 = f["total_cotizado"] / maximo * 100
        w2 = f["total_pagado"] / maximo * 100
        partes.append(
            f'<div style="margin-bottom:16px;">'
            f'<div style="display:flex;justify-content:space-between;color:{COLOR_TEXTO};font-size:.9rem;">'
            f'<span>{html.escape(f["estilo"])}</span>'
            f'<span>{clp(f["total_cotizado"])} / {clp(f["total_pagado"])}</span></div>'
            f'<div style="background:{COLOR_PISTA};height:8px;border-radius:4px;margin-top:6px;">'
            f'<div style="width:{w1:.1f}%;height:8px;border-radius:4px;background:{COLOR_COTIZADO};"></div></div>'
            f'<div style="background:{COLOR_PISTA};height:8px;border-radius:4px;margin-top:4px;">'
            f'<div style="width:{w2:.1f}%;height:8px;border-radius:4px;background:{COLOR_RECIBIDO};"></div></div>'
            f'</div>'
        )
    return "".join(partes)


# --------------------------------------------------------------- vista dueño
def _vista_dueno(db):
    user = st.session_state.get("user") or {}
    nombre = user.get("nombre")
    saludo = f"Hola, {nombre}." if nombre else "Hola."
    col_top1, col_top2 = st.columns([3, 1], vertical_alignment="center")
    with col_top1:
        _titulo(f"{saludo} Este es el pulso de tu negocio y lo que viene en tu agenda.")
        _subtitulo("Resumen histórico de cotizaciones, pagos y agenda.")
    with col_top2:
        _boton_nueva_cotizacion()

    # --- KPIs
    try:
        kpis = dash.obtener_kpis(db, user) or {}
    except Exception as e:
        alert(f"No se pudieron cargar los KPIs: {str(e)}", "error")
        kpis = {}

    if kpis:
        fila1 = st.columns(3)
        with fila1[0]:
            kpi_card("Total cotizado", clp(kpis.get("total_cotizado", 0)))
            st.caption("Valor comprometido · no es caja")
        with fila1[1]:
            kpi_card("Tasa de reserva", pct(kpis.get("tasa_reserva", 0)))
            st.caption(
                f'{kpis.get("cotizaciones_reservadas", 0)} de {kpis.get("cotizaciones_total", 0)} '
                "· confirmados + finalizados"
            )
        with fila1[2]:
            kpi_card("Pagos recibidos", clp(kpis.get("total_pagado", 0)))
            st.caption("Suma de movimientos registrados")

        fila2 = st.columns(3)
        with fila2[0]:
            kpi_card("Reactivación con abono", pct(kpis["tasa_reactivacion"]))
            st.caption(
                f'{kpis.get("reactivadas", 0)} reactivada(s) / '
                f'{kpis.get("sin_abono_3_dias", 0)} sin abono tras 3 días'
            )
        with fila2[1]:
            kpi_card("Cuentas por cobrar", clp(kpis.get("cuentas_por_cobrar", 0)))
            st.caption("Cotizado menos pagos recibidos")
        with fila2[2]:
            kpi_card("Reagendamientos", str(kpis.get("reagendamientos", 0)))
            st.caption("Historial total")

    st.markdown("<br>", unsafe_allow_html=True)

    # --- Grid de cards premium (2 columnas)
    c1, c2 = st.columns(2)

    with c1:
        st.markdown(
            """
            <div class="premium-card">
                <div class="premium-card-header">
                    <div class="premium-card-title">De la consulta a la reserva</div>
                    <div class="premium-card-subtitle">Estado de cotización, no de cita</div>
                </div>
                <div class="premium-card-body">
            """,
            unsafe_allow_html=True,
        )
        try:
            embudo = dash.obtener_embudo(db, user) or []
        except Exception as e:
            alert(f"No se pudo cargar el embudo: {str(e)}", "error")
            embudo = []
        if embudo:
            st.markdown(
                "".join(_fila_resumen(e["estado_caja"], e["cantidad"]) for e in embudo),
                unsafe_allow_html=True,
            )
            st.caption(
                "Los finalizados con saldo pendiente requieren conciliación. "
                "No se presumen pagos ausentes."
            )
        else:
            st.caption("Sin datos de embudo.")
        st.markdown("</div></div>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        st.markdown(
            """
            <div class="premium-card">
                <div class="premium-card-header">
                    <div class="premium-card-title">Seguimientos pendientes</div>
                    <div class="premium-card-subtitle">Gestión manual por WhatsApp</div>
                </div>
                <div class="premium-card-body">
            """,
            unsafe_allow_html=True,
        )
        try:
            seg = dash.obtener_seguimientos(db, user) or {}
        except Exception as e:
            alert(f"No se pudieron cargar los seguimientos: {str(e)}", "error")
            seg = {}
        if seg:
            st.markdown(
                _fila_resumen("Sin abono hace más de 3 días", len(seg.get("cotizaciones_sin_abono", [])))
                + _fila_resumen("Recordatorios para mañana", len(seg.get("recordatorios_manana", [])))
                + _fila_resumen("Encuestas de satisfacción", len(seg.get("encuestas_pendientes", []))),
                unsafe_allow_html=True,
            )
        else:
            st.info("No hay seguimientos pendientes.")
        st.markdown("</div></div>", unsafe_allow_html=True)

    with c2:
        st.markdown(
            """
            <div class="premium-card">
                <div class="premium-card-header">
                    <div class="premium-card-title">Próximas sesiones</div>
                    <div class="premium-card-subtitle">Agenda de citas próximas</div>
                </div>
                <div class="premium-card-body">
            """,
            unsafe_allow_html=True,
        )
        try:
            sesiones = dash.obtener_proximas_sesiones(db, user) or []
        except Exception as e:
            alert(f"No se pudieron cargar las sesiones: {str(e)}", "error")
            sesiones = []
        _tabla_sesiones(sesiones)
        st.markdown("</div></div>", unsafe_allow_html=True)


# ------------------------------------------------------------ vista tatuador
def _vista_tatuador(db):
    user = st.session_state.get("user") or {}
    col_top1, col_top2 = st.columns([3, 1], vertical_alignment="center")
    with col_top1:
        _titulo("Tu agenda y tus registros autorizados.")
        _subtitulo("Solo ves los registros asignados a tu cuenta.")
    with col_top2:
        _boton_nueva_cotizacion()

    try:
        sesiones = dash.obtener_proximas_sesiones(db, user) or []
        seg = dash.obtener_seguimientos(db, user) or {}
    except Exception as e:
        alert(f"No se pudieron cargar los datos: {str(e)}", "error")
        sesiones = []
        seg = {}

    hoy = hoy_chile().isoformat()
    sesiones = sesiones or []
    sesiones_hoy = [s for s in sesiones if str(s.get("fecha_cita", ""))[:10] == hoy]
    pendientes = 0
    if seg:
        pendientes = (
            len(seg.get("cotizaciones_sin_abono", []))
            + len(seg.get("recordatorios_manana", []))
            + len(seg.get("encuestas_pendientes", []))
        )
    c1, c2, c3 = st.columns(3)
    with c1:
        kpi_card("Mis sesiones de hoy", str(len(sesiones_hoy)))
    with c2:
        kpi_card("Mis próximas sesiones", str(len(sesiones)))
    with c3:
        kpi_card("Mis seguimientos", str(pendientes))
        st.caption("Pendientes de gestión manual")

    st.markdown("<br>", unsafe_allow_html=True)

    panel_title("Hoy en el estudio")
    st.caption("Disponibilidad compartida · una sesión por bloque y tatuador")
    _tabla_sesiones(sesiones_hoy)

    panel_title("Mis próximas sesiones")
    _tabla_sesiones(sesiones)


# -------------------------------------------------------------------- render
def render():
    if not st.session_state.get("access_token"):
        st.session_state.page = "acceso"
        st.rerun()

    user = st.session_state.get("user")
    if not user:
        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
        return

    try:
        with get_db() as db:
            if is_dueno():
                _vista_dueno(db)
            elif is_tatuador():
                _vista_tatuador(db)
            else:
                alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
    except Exception as e:
        alert(f"No se pudo conectar a la base de datos: {str(e)}", "error")
