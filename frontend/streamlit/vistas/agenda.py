import streamlit as st
from datetime import date, timedelta, datetime as _dt
from collections import defaultdict
from utils.db import get_db
from utils.agenda import filtrar_citas_activas
from utils.formato import hoy_chile, MESES
from components.kpi_cards import alert
from theme import load_theme
from app.services import citas as citas_svc


BLOQUES = ["10:00", "13:00", "16:00", "18:00"]
DIAS_SEMANA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


def _norm_fecha(valor):
    if isinstance(valor, date) and not isinstance(valor, _dt):
        return valor
    if isinstance(valor, _dt):
        return valor.date()
    if isinstance(valor, str):
        return date.fromisoformat(str(valor)[:10])
    return date.fromisoformat(str(valor)[:10])


def _norm_hora(valor):
    if isinstance(valor, _dt):
        return valor.strftime("%H:%M")
    if hasattr(valor, "strftime"):
        return valor.strftime("%H:%M")
    return str(valor)[:5]


def _norm_tatuador(valor):
    return str(valor) if valor is not None else None


def _mapas_ocupacion(citas):
    citas_activas = filtrar_citas_activas(citas)
    citas_por_tatuador = {}
    citas_por_bloque = defaultdict(list)

    for cita in citas_activas:
        try:
            fecha = _norm_fecha(cita["fecha_cita"])
            bloque = _norm_hora(cita.get("hora_bloque"))
            id_tatuador = _norm_tatuador(cita.get("id_tatuador"))
        except Exception:
            continue

        citas_por_tatuador[(fecha.isoformat(), bloque, id_tatuador)] = cita
        citas_por_bloque[(fecha.isoformat(), bloque)].append(cita)

    return citas_por_tatuador, citas_por_bloque


def _tarjeta_cita(cita, bloque, user):
    id_cita = cita.get("id_cita")
    id_cotizacion = cita.get("id_cotizacion")
    nombre_cli = cita.get("cliente_nombre", "Cliente")
    codigo_cot = str(id_cotizacion)[:8] if id_cotizacion else "—"
    estado = cita.get("estado_cita", "Agendada")
    responsable = cita.get("tatuador_nombre") or "—"
    abono_valido = cita.get("estado_caja") or "—"

    clase_estado = {
        "Agendada": "cal-cell-agendada",
        "Reagendada": "cal-cell-reagendada",
        "Cancelada": "cal-cell-cancelada",
        "Atendida": "cal-cell-agendada",
    }.get(estado, "cal-cell-agendada")

    texto_estado = {
        "Agendada": "✅ Agendada",
        "Reagendada": "⚠ Reagendada",
        "Cancelada": "✕ Cancelada",
        "Atendida": "✅ Atendida",
    }.get(estado, estado)

    st.markdown(
        f"""
        <div class="cal-cell {clase_estado}" style="display:flex; flex-direction:column; aspect-ratio:auto; height:auto; margin-bottom:0.25rem; padding:0.4rem; font-size:0.65rem;">
            <div style="font-weight:700; font-size:0.6rem; text-transform:uppercase; margin-bottom:0.15rem; opacity:0.9;">{bloque}</div>
            <div class="cal-cell-label">{texto_estado}</div>
            <div class="cal-cell-client">{nombre_cli}</div>
            <div class="cal-cell-code">C-{codigo_cot}</div>
            <div class="cal-cell-resp">{responsable}</div>
            <div style="font-size:0.55rem; color:#a1a1aa; text-align:center; margin-top:0.125rem; opacity:0.8;">Abono: {abono_valido}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("Abrir ficha", key=f"abrir_cita_{id_cita}", width='stretch'):
        st.session_state.page = "cotizacion"
        st.session_state.cotizacion_estado = "ficha"
        st.session_state.id_cotizacion_abierta = str(id_cotizacion)
        st.rerun()


def _celda_vacia(bloque):
    st.markdown(
        f"""
        <div class="cal-cell cal-cell-empty" style="display:flex; flex-direction:column; aspect-ratio:auto; height:auto; margin-bottom:0.25rem; padding:0.4rem; font-size:0.65rem;">
            <div style="font-weight:700; font-size:0.6rem; text-transform:uppercase; margin-bottom:0.15rem; opacity:0.5;">{bloque}</div>
            <div class="cal-cell-label">◯ Disponible</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render():
    load_theme()

    user = st.session_state.get("user")
    if not user:
        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
        return

    id_cotizacion_para_agenda = st.session_state.get("id_cotizacion_para_agenda", None)
    if id_cotizacion_para_agenda:
        del st.session_state.id_cotizacion_para_agenda

    with get_db() as db:
        citas = citas_svc.obtener_citas(db, user) or []

    rol = user.get("rol")

    # --- Estado de navegación del calendario ---
    if "cal_offset" not in st.session_state:
        st.session_state.cal_offset = 0

    col_nav1, col_nav2, col_nav3 = st.columns([1, 3, 1])
    with col_nav1:
        if st.button("◀", key="cal_prev", width='stretch'):
            st.session_state.cal_offset -= 1
            st.rerun()
    with col_nav2:
        hoy_real = hoy_chile()
        lunes_real = hoy_real - timedelta(days=hoy_real.weekday())
        mes_idx = (lunes_real + timedelta(weeks=st.session_state.cal_offset)).month - 1
        anio = (lunes_real + timedelta(weeks=st.session_state.cal_offset)).year
        mes_actual = f"{MESES[mes_idx].capitalize()} {anio}"
        st.markdown(
            f'<div style="text-align:center; font-weight:700; font-size:1.125rem; color:#ffffff;">{mes_actual}</div>',
            unsafe_allow_html=True,
        )
        if st.button("Hoy", key="cal_hoy", width='stretch'):
            st.session_state.cal_offset = 0
            st.rerun()
    with col_nav3:
        if st.button("▶", key="cal_next", width='stretch'):
            st.session_state.cal_offset += 1
            st.rerun()

    lunes = hoy_real + timedelta(weeks=st.session_state.cal_offset) - timedelta(days=hoy_real.weekday())

    # --- Mapa de tatuadores: id -> nombre (para mostrar nombres, no UUIDs) ---
    tatuadores_map = {}
    for c in citas:
        id_tat = c.get("id_tatuador")
        nom_tat = c.get("tatuador_nombre") or f"Tatuador {str(id_tat)[:8]}"
        if id_tat:
            tatuadores_map[_norm_tatuador(id_tat)] = nom_tat

    # Opciones del selectbox: nombres legibles, no UUIDs
    opciones_tatuadores = ["Todos"] + sorted(set(tatuadores_map.values()))

    tatuador_sel_nombre = st.selectbox(
        "Seleccionar Tatuador",
        opciones_tatuadores,
        key="agenda_tatuador_sel",
    )

    # Determinar id_tatuador para filtro
    id_tat_filtro = None
    if tatuador_sel_nombre != "Todos":
        for id_tat, nom in tatuadores_map.items():
            if nom == tatuador_sel_nombre:
                id_tat_filtro = id_tat
                break

    # Si rol es tatuador, forzar filtro a su propio id
    if rol == "tatuador":
        id_tat_filtro = _norm_tatuador(user.get("id_usuario"))

    # --- Indexar citas ---
    citas_por_tatuador, citas_por_bloque = _mapas_ocupacion(citas)

    # --- Grid del calendario (1 semana) ---
    inicio_semana = lunes
    fin_semana = lunes + timedelta(days=6)

    st.markdown(
        '<div style="background:#111827;border:1px solid rgba(255,255,255,0.08);border-radius:10px;padding:1.1rem 1.25rem;margin-bottom:0.5rem;">',
        unsafe_allow_html=True,
    )

    # Etiqueta de la semana
    st.markdown(
        f'<div style="display:flex; align-items:center; gap:0.5rem; margin:0.25rem 0 0.5rem 0;">'
        f'<div style="font-weight:700; font-size:0.875rem; color:#c9d1d9; white-space:nowrap; min-width:130px;">'
        f'{inicio_semana.day}/{inicio_semana.month} &mdash; {fin_semana.day}/{fin_semana.month}'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    # Columnas de días (7 días). Los 4 bloques van apilados dentro de cada celda de día.
    cols = st.columns(7)

    for i, dia_nombre in enumerate(DIAS_SEMANA):
        f_dia = inicio_semana + timedelta(days=i)
        with cols[i]:
            # Encabezado del día
            st.markdown(
                f'<div style="text-align:center; font-weight:600; font-size:0.75rem; color:#ffffff; padding:0.25rem 0; border-bottom:1px solid #30363d; margin-bottom:0.25rem;">'
                f'{dia_nombre[:3]}<br><span style="font-size:0.65rem; color:#a1a1aa;">{f_dia.day}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
            # Bloques de hora apilados dentro del día
            for bloque in BLOQUES:
                fecha_str = f_dia.isoformat()

                if id_tat_filtro is None:
                    citas_celda = citas_por_bloque.get((fecha_str, bloque), [])
                else:
                    cita = citas_por_tatuador.get((fecha_str, bloque, id_tat_filtro))
                    citas_celda = [cita] if cita else []

                if citas_celda:
                    for cita in citas_celda:
                        _tarjeta_cita(cita, bloque, user)
                else:
                    _celda_vacia(bloque)

    st.markdown('</div>', unsafe_allow_html=True)
