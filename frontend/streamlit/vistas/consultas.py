import streamlit as st
from types import SimpleNamespace
from datetime import date, datetime as _dt
from utils.db import get_db
from utils.agenda import filtrar_citas_activas
from components.kpi_cards import panel_title, alert, pagina_header
from theme import load_theme
from app.services import citas as citas_svc
from app.services import cotizaciones as cotizaciones_svc
from app.services import reactivaciones as reactivaciones_svc


BLOQUES = ["10:00", "13:00", "16:00", "18:00"]
DIAS_SEMANA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


def _mapa_ocupacion_citas(citas):
    citas_activas = filtrar_citas_activas(citas)
    citas_index = {}

    for cita in citas_activas:
        try:
            fecha = cita["fecha_cita"]
            if isinstance(fecha, str):
                fecha = date.fromisoformat(fecha)
            elif isinstance(fecha, _dt):
                fecha = fecha.date()
            elif not isinstance(fecha, date):
                fecha = date.fromisoformat(str(fecha)[:10])
        except Exception:
            continue

        hora = cita.get("hora_bloque")
        if isinstance(hora, _dt):
            hora = hora.strftime("%H:%M")
        elif hasattr(hora, "strftime"):
            hora = hora.strftime("%H:%M")
        else:
            hora = str(hora)[:5]

        id_tatuador = cita.get("id_tatuador")
        id_tatuador = str(id_tatuador) if id_tatuador is not None else None
        citas_index[(fecha.isoformat(), hora, id_tatuador)] = cita

    return citas_index


def render_agenda_grid(citas, id_tatuador_filtro=None):
    from datetime import timedelta as _td
    hoy = date.today()
    lunes = hoy - _td(days=hoy.weekday())

    # --- DEBUG: citas recibidas ---
    citas_debug = []
    for c in (citas or []):
        citas_debug.append({
            "id_cita": str(c.get("id_cita", ""))[:8],
            "id_cotizacion": str(c.get("id_cotizacion", ""))[:8],
            "fecha_cita": str(c.get("fecha_cita")),
            "hora_bloque": str(c.get("hora_bloque")),
            "estado_cita": c.get("estado_cita"),
            "cliente": f"{c.get('cliente_nombre','')} {c.get('cliente_apellido','')}".strip(),
            "id_tatuador": str(c.get("id_tatuador", "")),
        })

    citas_index = _mapa_ocupacion_citas(citas)

    # --- DEBUG: fechas de celdas y comparación ---
    celdas_debug = []

    tatuadores = sorted(set(str(c.get("id_tatuador")) for c in citas if c.get("id_tatuador")))
    if id_tatuador_filtro:
        tatuador_sel = id_tatuador_filtro
    else:
        tatuador_sel = st.selectbox(
            "Seleccionar Tatuador",
            options=["Todos"] + [str(t) for t in tatuadores],
            key="agenda_tatuador_sel",
        )
        if tatuador_sel == "Todos":
            tatuador_sel = None

    st.markdown(
        '<p style="color:#a1a1aa; font-size:0.875rem; margin-bottom:1rem;">Agenda por tatuador | Lunes a Domingo | Bloques 10:00, 13:00, 16:00, 18:00 | Restricción: fecha_cita + hora_bloque + id_tatuador único. Citas simultáneas permitidas para tatuadores distintos.</p>',
        unsafe_allow_html=True,
    )

    cols = st.columns([1.2] + [1] * 7)
    cols[0].markdown('<div style="font-weight:600; color:#c9d1d9; padding:0.5rem 0; text-align:center;">Bloque / Día</div>', unsafe_allow_html=True)
    for i, dia_nombre in enumerate(DIAS_SEMANA):
        f_dia = lunes + _td(days=i)
        cols[i+1].markdown(
            f'<div style="font-weight:600; color:#e50914; text-align:center; padding:0.5rem 0; border-bottom:1px solid #1a1a1a;">{dia_nombre}<br><span style="font-size:0.7rem; color:#a1a1aa;">{f_dia.day}/{f_dia.month}</span></div>',
            unsafe_allow_html=True,
        )

    for bloque in BLOQUES:
        row_cols = st.columns([1.2] + [1] * 7)
        row_cols[0].markdown(
            f'<div style="font-weight:600; color:#c9d1d9; padding:0.5rem 0; text-align:center; border-bottom:1px solid #1a1a1a;">{bloque}</div>',
            unsafe_allow_html=True,
        )
        for i in range(7):
            f_dia = lunes + _td(days=i)
            f_dia_str = f_dia.isoformat()
            f_dia_type = type(f_dia).__name__

            key = (f_dia_str, bloque, tatuador_sel)
            cita = citas_index.get(key)

            celdas_debug.append({
                "fecha_celda": f_dia_str,
                "tipo_fecha_celda": f_dia_type,
                "bloque": bloque,
                "tatuador": tatuador_sel,
                "cita_encontrada": cita is not None,
                "id_cita": str(cita.get("id_cita", ""))[:8] if cita else None,
            })

            with row_cols[i+1]:
                if cita:
                    nombre_cli = cita.get("cliente_nombre", "Cliente")
                    estado = cita.get("estado_cita", "Agendada")
                    color_estado = {
                        "Agendada": "#58a6ff",
                        "Reagendada": "#d29922",
                        "Cancelada": "#e50914",
                        "Atendida": "#00d084",
                    }.get(estado, "#a1a1aa")
                    st.markdown(
                        f'<div style="background:rgba(229,9,20,0.1); border:1px solid {color_estado}; border-radius:6px; padding:0.5rem; min-height:90px; display:flex; flex-direction:column; justify-content:center; text-align:center; color:#ffffff; font-size:0.75rem;">'
                        f'<div style="font-weight:600; color:{color_estado};">{estado}</div>'
                        f'<div style="font-size:0.65rem; margin-top:0.2rem;">{nombre_cli}</div>'
                        f'<div style="font-size:0.65rem; margin-top:0.1rem; color:#a1a1aa;">Tat: {str(cita.get("id_tatuador",""))[:8]}...</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        '<div style="background:transparent; border:1px dashed #1a1a1a; border-radius:6px; padding:0.5rem; min-height:90px; display:flex; flex-direction:column; justify-content:center; text-align:center; color:#1a1a1a; font-size:0.75rem;">Libre</div>',
                        unsafe_allow_html=True,
                    )

    # --- DEBUG: mostrar tablas de depuración ---
    with st.expander("🔍 Debug agenda (solo desarrollo)", expanded=False):
        st.markdown(f"**Citas recibidas por render_agenda_grid: {len(citas_debug)}**")
        if citas_debug:
            st.dataframe(citas_debug, width='stretch', hide_index=True)
        st.markdown(f"**Celdas de la semana evaluadas: {len(celdas_debug)}**")
        if celdas_debug:
            st.dataframe(celdas_debug, width='stretch', hide_index=True)


def render():
    load_theme()

    if not st.session_state.get("access_token"):
        st.session_state.page = "acceso"
        st.rerun()

    user = st.session_state.get("user")
    if not user:
        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
        return

    with get_db() as db:
        resp_citas = citas_svc.obtener_citas(db, user)
        citas = resp_citas if resp_citas else []

    pagina_header(
        "Consultas y Seguimiento",
        "Agenda semanal, agendamiento de citas y gestión de reactivaciones por WhatsApp.",
    )

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title("Agenda Semanal por Tatuador")
    render_agenda_grid(citas)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<hr class="divider">', unsafe_allow_html=True)

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title("Agendar / Reagendar Cita")
    st.markdown('<p style="color:#a1a1aa; font-size:0.875rem; margin-bottom:1rem;">Bloques: 10:00, 13:00, 16:00, 18:00 | Lunes a domingo | Restricción: fecha_cita + hora_bloque + id_tatuador (único por tatuador). Citas simultáneas permitidas para tatuadores distintos.</p>', unsafe_allow_html=True)

    with st.form("form_agendar"):
        col1, col2, col3 = st.columns(3)
        with col1:
            id_cot = st.text_input("ID Cotización *", placeholder="UUID")
        with col2:
            fecha = st.date_input("Fecha *", min_value=date.today())
        with col3:
            hora = st.selectbox("Bloque Horario *", BLOQUES)
        col4, col5 = st.columns(2)
        with col4:
            id_tat = st.text_input("ID Tatuador *", placeholder="UUID del tatuador")
        with col5:
            estado_cita = st.selectbox("Estado Cita", ["Agendada", "Reagendada"], index=0)

        submitted = st.form_submit_button("Agendar Cita", type="primary", width='stretch')
        if submitted:
            if not id_cot or not id_tat:
                alert("ID Cotización e ID Tatuador son obligatorios.", "error")
            else:
                try:
                    datos = SimpleNamespace(
                        id_cotizacion=id_cot,
                        fecha_cita=str(fecha),
                        hora_bloque=hora,
                        id_tatuador=id_tat,
                        id_motivo=1,
                        estado_cita=estado_cita,
                    )
                    citas_svc.crear_cita(db, datos, user)
                    st.success("Cita agendada correctamente")
                    st.rerun()
                except Exception as e:
                    alert(str(e), "error")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<hr class="divider">', unsafe_allow_html=True)

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title("Mis Citas")
    if citas:
        st.dataframe(citas, width='stretch', hide_index=True)

        panel_title("Reagendar / Cancelar Cita")
        col1, col2, col3 = st.columns(3)
        with col1:
            id_cita_mod = st.text_input("ID Cita a modificar")
        with col2:
            accion = st.selectbox("Acción", ["Reagendar", "Cancelar"])

        if accion == "Reagendar":
            col4, col5 = st.columns(2)
            with col4:
                nueva_fecha = st.date_input("Nueva Fecha", min_value=date.today())
            with col5:
                nueva_hora = st.selectbox("Nuevo Bloque", BLOQUES)
            if st.button("Reagendar", type="secondary", width='stretch'):
                if not id_cita_mod:
                    alert("Ingrese el ID de la cita.", "error")
                else:
                    try:
                        citas_svc.reagendar_cita(db, id_cita_mod, str(nueva_fecha), nueva_hora, user)
                        st.success("Cita reagendada")
                        st.rerun()
                    except Exception as e:
                        alert(str(e), "error")
        else:
            id_motivo = st.selectbox("Motivo de Cancelación", [
                "Cliente no asistió", "Reprogramación por cliente",
                "Imprevisto del tatuador", "Sin respuesta a confirmación",
                "Abono retenido por reagendamiento excedido"
            ])
            if st.button("Cancelar Cita", type="secondary", width='stretch'):
                if not id_cita_mod:
                    alert("Ingrese el ID de la cita.", "error")
                else:
                    try:
                        citas_svc.cancelar_cita(db, id_cita_mod, 1, user)
                        st.success("Cita cancelada")
                        st.rerun()
                    except Exception as e:
                        alert(str(e), "error")
    else:
        st.info("No tiene citas registradas.")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<hr class="divider">', unsafe_allow_html=True)

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title("Cotizaciones que Requieren Seguimiento")
    st.markdown('<p style="color:#a1a1aa; font-size:0.875rem; margin-bottom:1rem;">Estado Solo cotizando o Abono pendiente con más de 3 días sin abono.</p>', unsafe_allow_html=True)
    try:
        seg = cotizaciones_svc.obtener_cotizaciones_seguimiento(db)
        if seg:
            st.dataframe(seg, width='stretch', hide_index=True)
        else:
            st.info("No hay cotizaciones que requieran seguimiento.")
    except Exception as e:
        alert(str(e), "error")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<hr class="divider">', unsafe_allow_html=True)

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title("Reactivaciones y WhatsApp")
    st.markdown('<p style="color:#a1a1aa; font-size:0.875rem; margin-bottom:1rem;">Generar enlaces dinámicos de WhatsApp para reactivar cotizaciones.</p>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        id_cot_ws = st.text_input("ID Cotización para Reactivar")
    with col2:
        tipo_msg = st.selectbox("Tipo de Mensaje", [
            "Reactivacion Cotizacion", "Recordatorio Dia Previo", "Encuesta Satisfaccion"
        ])
    if st.button("Generar Enlace WhatsApp", type="secondary", width='stretch'):
        try:
            datos = SimpleNamespace(
                id_cotizacion=id_cot_ws,
                tipo_mensaje=tipo_msg,
                fecha_confirmado_envio=None,
                id_usuario_confirma=user.get("id_usuario"),
                id_motivo_cierre=None,
            )
            reactivaciones_svc.crear_reactivacion(db, datos)
            st.success("Reactivación generada")
        except Exception as e:
            alert(str(e), "error")
    st.markdown('</div>', unsafe_allow_html=True)


if __name__ == "__main__":
    render()
