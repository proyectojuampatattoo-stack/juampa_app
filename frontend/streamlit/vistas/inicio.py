import html

import streamlit as st

from utils.db import get_db
from utils.session import is_dueno, is_tatuador
from utils.formato import clp, pct, fecha_larga, hora_corta, hoy_chile
from components.kpi_cards import kpi_card, panel_title, alert
from components.tables import render_tabla_estilizada
from app.services import dashboard as dash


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


def _tabla_sesiones(sesiones, key_prefix="sesiones"):
    sesiones = sesiones or []
    pagina_key = f"pagina_{key_prefix}"
    tamano_key = f"tamano_{key_prefix}"
    tamano_actual = len(sesiones)

    if st.session_state.get(tamano_key) != tamano_actual:
        st.session_state[pagina_key] = 0
        st.session_state[tamano_key] = tamano_actual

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
                "Cliente": cliente,
                "Responsable": s.get("responsable_nombre") or "—",
                "Estado": s["estado_cita"],
            }
        )

    total_paginas = (len(filas) + 9) // 10
    pagina = st.session_state.get(pagina_key, 0)
    if not isinstance(pagina, int) or isinstance(pagina, bool):
        pagina = 0
    pagina = max(0, min(pagina, total_paginas - 1))
    st.session_state[pagina_key] = pagina
    inicio = pagina * 10

    render_tabla_estilizada(
        filas[inicio:inicio + 10],
        key="tabla_proximas_sesiones",
        class_name="tabla-sesiones-dashboard",
    )

    if total_paginas > 1:
        anterior, indicador, siguiente = st.columns([1, 2, 1], vertical_alignment="center")
        with anterior:
            if st.button(
                "Anterior",
                key=f"anterior_{key_prefix}",
                disabled=pagina == 0,
            ):
                st.session_state[pagina_key] = pagina - 1
                st.rerun()
        with indicador:
            st.caption(f"Página {pagina + 1} de {total_paginas} · {len(filas)} sesiones")
        with siguiente:
            if st.button(
                "Siguiente",
                key=f"siguiente_{key_prefix}",
                disabled=pagina == total_paginas - 1,
            ):
                st.session_state[pagina_key] = pagina + 1
                st.rerun()


def _fila_resumen(etiqueta, cantidad):
    return (
        '<div class="dashboard-summary-row">'
        f'<span>{html.escape(etiqueta)}</span>'
        f'<span>{cantidad}</span></div>'
    )


# --------------------------------------------------------------- vista dueño
def _vista_dueno(db):
    user = st.session_state.get("user") or {}
    nombre = user.get("nombre")
    saludo = f"Hola, {nombre}." if nombre else "Hola."
    col_top1, col_top2 = st.columns([5, 1.1], vertical_alignment="center")
    with col_top1:
        _titulo("Bienvenido a Juampa Tattoo. Este es el pulso de tu estudio y lo que viene en tu agenda.")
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

    # --- Resumen y seguimientos
    c1, c2 = st.columns([1, 1])

    with c1:
        with st.container(border=True, key="dashboard_embudo"):
            st.markdown(
                '<div class="dashboard-panel-title">De la consulta a la reserva</div>'
                '<div class="dashboard-panel-subtitle">Estado de cotización, no de cita</div>',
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

    with c2:
        with st.container(border=True, key="dashboard_seguimientos"):
            st.markdown(
                '<div class="dashboard-panel-title">Seguimientos pendientes</div>'
                '<div class="dashboard-panel-subtitle">Gestión manual por WhatsApp</div>',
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

        with st.container(border=True, key="dashboard_importes_por_estilo"):
            st.markdown(
                '<div class="dashboard-panel-title">Importes por estilo</div>'
                '<div class="dashboard-panel-subtitle">Totales cotizados por estilo de tatuaje</div>',
                unsafe_allow_html=True,
            )
            try:
                importes = dash.obtener_importes_por_estilo(db, user) or []
            except Exception as e:
                alert(f"No se pudieron cargar los importes por estilo: {str(e)}", "error")
                importes = []
            if importes:
                st.markdown(
                    "".join(
                        _fila_resumen(imp.get("estilo") or "—", clp(imp.get("total_cotizado", 0)))
                        for imp in importes
                    ),
                    unsafe_allow_html=True,
                )
            else:
                st.info("Sin importes por estilo registrados.")

    with st.container(border=True, key="dashboard_proximas_sesiones"):
        panel_title("Próximas sesiones")
        st.caption("Agenda de citas próximas")
        try:
            sesiones = dash.obtener_proximas_sesiones(db, user) or []
        except Exception as e:
            alert(f"No se pudieron cargar las sesiones: {str(e)}", "error")
            sesiones = []
        _tabla_sesiones(sesiones, key_prefix="sesiones_dueno_proximas")


# ------------------------------------------------------------ vista tatuador
def _vista_tatuador(db):
    user = st.session_state.get("user") or {}
    col_top1, col_top2 = st.columns([5, 1.1], vertical_alignment="center")
    with col_top1:
        _titulo("Bienvenido al estudio Juampa Tattoo. Este es el pulso de tu agenda y cotizaciones.")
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
    if not sesiones_hoy:
        st.info("No hay sesiones agendadas para hoy.")
    else:
        _tabla_sesiones(sesiones_hoy, key_prefix="sesiones_tatuador_hoy")

    panel_title("Mis próximas sesiones")
    _tabla_sesiones(sesiones, key_prefix="sesiones_tatuador_proximas")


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
