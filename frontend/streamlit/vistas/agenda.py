import streamlit as st
from datetime import date, timedelta, datetime as _dt
from collections import defaultdict
from io import BytesIO
from utils.db import get_db
from utils.agenda import filtrar_citas_activas
from app.validators.agenda import motivo_bloque_no_agendable
from utils.formato import hoy_chile, MESES, ahora_chile
from app.validators.agenda import motivo_bloque_no_agendable
from components.kpi_cards import alert, pagina_header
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


def _estado_bloque_png(motivo, reservado):
    """Devuelve (etiqueta, color) para una celda de la agenda PNG.

    motive: 'Feriado', 'Pasado' o None. reservado: bool (solo relevante cuando
    motivo no es Feriado ni Pasado).
    """
    if motivo == "Feriado":
        return "FERIADO", "#7C3AED"
    if motivo == "Pasado":
        return "NO DISP.", "#475569"
    if reservado:
        return "RESERVADO", "#FF2E54"
    return "LIBRE", "#10b981"


def _generar_imagen_agenda_redes(
    inicio_semana,
    fin_semana,
    tatuador_nombre,
    citas_por_tatuador,
    citas_por_bloque,
    id_tat_filtro,
):
    from PIL import Image, ImageDraw, ImageFont

    imagen = Image.new("RGB", (1080, 1350), "#0f172a")
    dibujo = ImageDraw.Draw(imagen)

    def cargar_fuente(tamano, negrita=False):
        fuentes = (
            ("DejaVuSans-Bold.ttf", "arialbd.ttf")
            if negrita
            else ("DejaVuSans.ttf", "arial.ttf")
        )
        for fuente in fuentes:
            try:
                return ImageFont.truetype(fuente, tamano)
            except OSError:
                continue
        return ImageFont.load_default()

    fuente_titulo = cargar_fuente(34, negrita=True)
    fuente_nombre = cargar_fuente(28, negrita=True)
    fuente_fecha = cargar_fuente(22)
    fuente_dia = cargar_fuente(19, negrita=True)
    fuente_fecha_dia = cargar_fuente(17)
    fuente_bloque = cargar_fuente(20, negrita=True)
    fuente_estado = cargar_fuente(14, negrita=True)
    fuente_pie = cargar_fuente(22, negrita=True)

    dibujo.rounded_rectangle((44, 44, 1036, 250), radius=24, fill="#111827")
    dibujo.rounded_rectangle((44, 44, 56, 250), radius=6, fill="#FF2E54")
    dibujo.text(
        (82, 78),
        "JUAMPA TATTOO · AGENDA DISPONIBLE",
        fill="#f8fafc",
        font=fuente_titulo,
    )
    dibujo.text(
        (82, 138),
        str(tatuador_nombre or "Agenda general"),
        fill="#10b981",
        font=fuente_nombre,
    )
    rango = (
        f"{inicio_semana.strftime('%d/%m/%Y')} - "
        f"{fin_semana.strftime('%d/%m/%Y')}"
    )
    dibujo.text((82, 194), rango, fill="#cbd5e1", font=fuente_fecha)

    margen = 44
    separacion = 8
    ancho_columna = (1080 - (2 * margen) - (6 * separacion)) // 7
    alto_dia = 82
    alto_bloque = 148
    separacion_filas = 10
    ahora = ahora_chile()
    y_dia = 286
    y_bloques = 382

    for indice, dia_nombre in enumerate(DIAS_SEMANA):
        x = margen + indice * (ancho_columna + separacion)
        fecha_dia = inicio_semana + timedelta(days=indice)
        dibujo.rounded_rectangle(
            (x, y_dia, x + ancho_columna, y_dia + alto_dia),
            radius=14,
            fill="#111827",
        )
        dibujo.text(
            (x + ancho_columna // 2, y_dia + 26),
            dia_nombre[:3].upper(),
            fill="#f8fafc",
            font=fuente_dia,
            anchor="mm",
        )
        dibujo.text(
            (x + ancho_columna // 2, y_dia + 58),
            fecha_dia.strftime("%d/%m"),
            fill="#94a3b8",
            font=fuente_fecha_dia,
            anchor="mm",
        )

        fecha_clave = fecha_dia.isoformat()
        for indice_bloque, bloque in enumerate(BLOQUES):
            y = y_bloques + indice_bloque * (alto_bloque + separacion_filas)
            motivo = motivo_bloque_no_agendable(fecha_dia, bloque, ahora)
            reservado = False
            if motivo not in ("Feriado", "Pasado"):
                if id_tat_filtro is None:
                    reservado = bool(citas_por_bloque.get((fecha_clave, bloque), []))
                else:
                    reservado = (
                        fecha_clave, bloque, id_tat_filtro
                    ) in citas_por_tatuador
            etiqueta_estado, color_estado = _estado_bloque_png(motivo, reservado)

            dibujo.rounded_rectangle(
                (x, y, x + ancho_columna, y + alto_bloque),
                radius=14,
                fill="#111827",
                outline="#263244",
                width=2,
            )
            dibujo.text(
                (x + ancho_columna // 2, y + 42),
                bloque,
                fill="#f8fafc",
                font=fuente_bloque,
                anchor="mm",
            )
            dibujo.rounded_rectangle(
                (x + 8, y + 78, x + ancho_columna - 8, y + 118),
                radius=10,
                fill=color_estado,
            )
            dibujo.text(
                (x + ancho_columna // 2, y + 98),
                etiqueta_estado,
                fill="#ffffff",
                font=fuente_estado,
                anchor="mm",
            )

    dibujo.line((44, 1108, 1036, 1108), fill="#263244", width=2)
    dibujo.text(
        (540, 1160),
        "Agenda tu próximo tatuaje por DM o WhatsApp",
        fill="#f8fafc",
        font=fuente_pie,
        anchor="mm",
    )
    dibujo.text(
        (540, 1206),
        "JUAMPA TATTOO",
        fill="#10b981",
        font=fuente_fecha_dia,
        anchor="mm",
    )

    salida = BytesIO()
    imagen.save(salida, format="PNG")
    salida.seek(0)
    return salida.getvalue()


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


def _celda_vacia(bloque, motivo=None):
    etiquetas = {
        None: "◯ Disponible",
        "Feriado": "⛔ Feriado",
        "Pasado": "— Pasado",
    }
    etiqueta = etiquetas.get(motivo, "◯ Disponible")
    clase_extra = " cal-cell-bloqueada" if motivo in ("Feriado", "Pasado") else ""

    st.markdown(
        f"""
        <div class="cal-cell cal-cell-empty{clase_extra}" style="display:flex; flex-direction:column; aspect-ratio:auto; height:auto; margin-bottom:0.25rem; padding:0.4rem; font-size:0.65rem;">
            <div style="font-weight:700; font-size:0.6rem; text-transform:uppercase; margin-bottom:0.15rem; opacity:0.5;">{bloque}</div>
            <div class="cal-cell-label">{etiqueta}</div>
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

    rol = user.get("rol")
    subtitulo = (
        "Tu agenda semanal asignada, con disponibilidad por bloque horario."
        if rol == "tatuador"
        else "Disponibilidad semanal por bloque horario y tatuador, con exportación limpia de cupos para redes sociales."
    )
    pagina_header("Agenda", subtitulo)

    id_cotizacion_para_agenda = st.session_state.get("id_cotizacion_para_agenda", None)
    if id_cotizacion_para_agenda:
        del st.session_state.id_cotizacion_para_agenda

    with get_db() as db:
        citas = citas_svc.obtener_citas(db, user) or []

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

    id_tat_filtro = None
    if rol != "tatuador":
        # Opciones del selectbox: nombres legibles, no UUIDs
        opciones_tatuadores = ["Todos"] + sorted(set(tatuadores_map.values()))

        tatuador_sel_nombre = st.selectbox(
            "Seleccionar Tatuador",
            opciones_tatuadores,
            key="agenda_tatuador_sel",
        )

        # Determinar id_tatuador para filtro
        if tatuador_sel_nombre != "Todos":
            for id_tat, nom in tatuadores_map.items():
                if nom == tatuador_sel_nombre:
                    id_tat_filtro = id_tat
                    break
    else:
        # Tatuador ve solo su propia agenda
        id_tat_filtro = _norm_tatuador(user.get("id_usuario"))

    # --- Indexar citas ---
    citas_por_tatuador, citas_por_bloque = _mapas_ocupacion(citas)

    # --- Grid del calendario (1 semana) ---
    inicio_semana = lunes
    fin_semana = lunes + timedelta(days=6)

    try:
        imagen_agenda = _generar_imagen_agenda_redes(
            inicio_semana,
            fin_semana,
            user.get("nombre") if rol == "tatuador" else tatuador_sel_nombre,
            citas_por_tatuador,
            citas_por_bloque,
            id_tat_filtro,
        )
    except ImportError:
        alert("La descarga en PNG requiere Pillow, que no está disponible en este entorno.", "warning")
    else:
        st.download_button(
            label="Descargar agenda para redes (PNG)",
            data=imagen_agenda,
            file_name=f"agenda_juampa_tattoo_{inicio_semana.isoformat()}.png",
            mime="image/png",
            key="agenda_descargar_redes_png",
        )

    st.markdown(
        '<div style="font-weight:700; font-size:0.875rem; color:#c9d1d9; white-space:nowrap; min-width:130px; margin:0.25rem 0 0.5rem 0;">'
        f'{inicio_semana.day}/{inicio_semana.month} &mdash; {fin_semana.day}/{fin_semana.month}'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Columnas de días (7 días). Los 4 bloques van apilados dentro de cada celda de día.
    cols = st.columns(7)

    with st.container(border=True):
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
                        _celda_vacia(bloque, motivo_bloque_no_agendable(f_dia, bloque, ahora_chile()))

