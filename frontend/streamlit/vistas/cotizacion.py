import html
import streamlit as st
from types import SimpleNamespace
from utils.db import get_db
from app.core.catalogos import SEXOS, CIUDADES
from components.kpi_cards import panel_title, alert, pagina_header, kpi_card, estado_badge, estado_campo
from theme import load_theme
from app.services import citas as citas_svc
from app.services import clientes as clientes_svc
from app.services import cotizaciones as cotizaciones_svc
from app.services import pagos as pagos_svc
from app.validators.clientes import normalizar_telefono, validar_cliente
from app.validators.edad import calcular_edad, validar_mayoria_edad
from app.validators.pagos import ABONO_MINIMO
from app.validators.agenda import FERIADOS
from utils.errores import mensaje_error
from utils.formato import (
    a_hora_chile,
    ahora_chile,
    clp,
    hoy_chile,
    telefono_valido,
    correo_valido,
    monto_cotizado_valido,
    MONTO_COTIZADO_MINIMO,
    INCREMENTO_MONTO_COTIZADO,
)
from utils.agenda import ESTADOS_CITA_ACTIVA, filtrar_bloques_agendables
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

CATEGORIAS = ["", "Ilustración Japonesa", "Old School", "Minimalista"]

SUBTITULO_SALDO = {
    "Solo cotizando": "Referencial · aún sin abono, no es deuda confirmada",
    "Abono pendiente": "Abono registrado · falta confirmar con la cita",
    "Abonado/confirmado": "Por cobrar al realizar la sesión",
    "Finalizado": "Si es mayor a $0, requiere conciliación",
    "Cancelado": "No aplica · cotización cancelada",
}


def _e(valor):
    """Escapa texto de BD o usuario para usarlo dentro de HTML."""
    return html.escape(str(valor)) if valor not in (None, "") else "—"


def _formatear_fecha_chile(valor):
    """Formatea una fecha/hora en zona horaria de Chile (America/Santiago) como 'HH:MM DD/MM/YYYY'."""
    if valor is None or valor == "":
        return "—"
    try:
        if isinstance(valor, datetime):
            dt = valor
        else:
            dt = datetime.fromisoformat(str(valor))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt_chile = dt.astimezone(ZoneInfo("America/Santiago"))
        return dt_chile.strftime("%H:%M %d/%m/%Y")
    except Exception:
        return "—"


def _formatear_cita(fecha, hora):
    """Une fecha y hora locales de Chile en formato 'HH:MM DD/MM/YYYY' (sin segundos)."""
    if fecha is None or fecha == "" or hora is None or hora == "":
        return "—"
    try:
        # Fecha: date o string YYYY-MM-DD
        if isinstance(fecha, date):
            fecha_fmt = fecha.strftime("%d/%m/%Y")
        else:
            fecha_str = str(fecha)[:10]
            fecha_fmt = date.fromisoformat(fecha_str).strftime("%d/%m/%Y")
        # Hora: time o string HH:MM:SS / HH:MM (sin segundos)
        if hasattr(hora, "strftime"):
            hora_fmt = hora.strftime("%H:%M")
        else:
            hora_str = str(hora)[:5]
            hora_fmt = hora_str
        return f"{hora_fmt} {fecha_fmt}"
    except Exception:
        return "—"


def _reset_formularios_ficha():
    for clave in (
        "mostrar_abono",
        "mostrar_agendar",
        "mostrar_reagendar",
        "mostrar_cancelar_cita",
        "mostrar_cancelar_cot",
        "mostrar_finalizar",
    ):
        st.session_state[clave] = False
    if "reagendar_fecha_seleccionada" in st.session_state:
        st.session_state.pop("reagendar_fecha_seleccionada")


def _limpiar_wizard_cliente():
    for k in (
        "id_cliente",
        "cliente_nombre",
        "wizard_datos_cliente",
        "wizard_cliente_existente",
        "wizard_busca_cliente",
        "wizard_cli_nombre",
        "wizard_cli_apellido",
        "wizard_cli_telefono",
        "wizard_cli_correo",
        "wizard_cli_medio",
        "wizard_cli_instagram",
        "wizard_cli_sexo",
        "wizard_cli_edad",
        "wizard_cli_nacimiento",
        "wizard_cli_es_menor",
        "wizard_cli_autorizacion",
        "wizard_cli_ciudad",
    ):
        st.session_state.pop(k, None)


def _limpiar_cliente():
    st.session_state["wizard_cli_reset"] = st.session_state.get("wizard_cli_reset", 0) + 1
    for k in ("wizard_cliente_existente", "id_cliente", "cliente_nombre"):
        st.session_state.pop(k, None)


def render():
    load_theme()

    if not st.session_state.get("access_token"):
        st.session_state.page = "acceso"
        st.rerun()

    user = st.session_state.get("user")
    if not user:
        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
        return

    id_usuario = user.get("id_usuario")

    # --- Estados de sesión ---
    if "cotizacion_estado" not in st.session_state:
        st.session_state.cotizacion_estado = "listado"
    if "id_cotizacion_abierta" not in st.session_state:
        st.session_state.id_cotizacion_abierta = None
    if "cotizacion_paso" not in st.session_state:
        st.session_state.cotizacion_paso = 1
    if "mostrar_abono" not in st.session_state:
        st.session_state.mostrar_abono = False
    if "mostrar_agendar" not in st.session_state:
        st.session_state.mostrar_agendar = False
    if "mostrar_reagendar" not in st.session_state:
        st.session_state.mostrar_reagendar = False
    if "mostrar_cancelar_cita" not in st.session_state:
        st.session_state.mostrar_cancelar_cita = False
    if "mostrar_cancelar_cot" not in st.session_state:
        st.session_state.mostrar_cancelar_cot = False
    if "mostrar_finalizar" not in st.session_state:
        st.session_state.mostrar_finalizar = False
    if "cot_page" not in st.session_state:
        st.session_state.cot_page = 1

    # ============================================================
    # ESTADO 1: LISTADO DE COTIZACIONES
    # ============================================================
    if st.session_state.cotizacion_estado == "listado":
        col_top1, col_top2 = st.columns([3, 1], vertical_alignment="center")
        with col_top1:
            pagina_header("Cotizaciones",
                        "Listado y administración de cotizaciones del estudio.")
        with col_top2:
            if st.button("+ Nueva cotización", type="primary", width="stretch"):
                _limpiar_cliente()
                st.session_state.cotizacion_estado = "crear"
                st.session_state.cotizacion_paso = 1
                st.rerun()

        try:
            with get_db() as db:
                cots = cotizaciones_svc.obtener_cotizaciones(db, user) or []
        except Exception as e:
            alert(mensaje_error(e), "error")
            cots = []

        if cots:
            # --- Filtros de búsqueda ---
            col_filtro1, col_filtro2 = st.columns([3, 1])
            with col_filtro1:
                filtro_texto = st.text_input(
                    "Buscar cotización",
                    placeholder="Cliente o código (ej: Camila o C-81e62bea)",
                    key="filtro_cot_texto",
                )
            with col_filtro2:
                filtro_estado = st.selectbox(
                    "Estado",
                    ["Todos", "Solo cotizando", "Abono pendiente",
                        "Abonado/confirmado", "Finalizado", "Cancelado"],
                    key="filtro_cot_estado",
                )

            # Filtrar en memoria (sin modificar cots original)
            cots_filtradas = []
            for c in cots:
                codigo = str(c.get("id_cotizacion", ""))[:8]
                nombre_completo = f"{c.get('cliente_nombre', '')} {c.get('cliente_apellido', '')}".strip(
                )
                coincide_texto = True
                if filtro_texto:
                    texto = filtro_texto.strip().lower()
                    coincide_texto = (
                        texto in nombre_completo.lower()
                        or texto in f"C-{codigo}".lower()
                        or texto in codigo.lower()
                    )
                coincide_estado = True
                if filtro_estado != "Todos":
                    coincide_estado = c.get("estado_caja") == filtro_estado
                if coincide_texto and coincide_estado:
                    cots_filtradas.append(c)

            if not cots_filtradas:
                alert("No hay cotizaciones que coincidan con el filtro.", "warning")
            else:
                # --- Paginación (patrón clientes) ---
                PAGE_SIZE = 10

                filtro_clave = (filtro_texto or "", filtro_estado)
                filtro_previo = st.session_state.get("cot_filtro_previo")
                tamano_previo = st.session_state.get("cot_tamano_previo")
                if filtro_previo != filtro_clave or tamano_previo != len(cots_filtradas):
                    st.session_state.cot_page = 1
                st.session_state.cot_filtro_previo = filtro_clave
                st.session_state.cot_tamano_previo = len(cots_filtradas)

                total_paginas = max(1, (len(cots_filtradas) + PAGE_SIZE - 1) // PAGE_SIZE)
                if st.session_state.cot_page > total_paginas:
                    st.session_state.cot_page = 1
                if st.session_state.cot_page < 1:
                    st.session_state.cot_page = 1

                inicio = (st.session_state.cot_page - 1) * PAGE_SIZE
                fin = inicio + PAGE_SIZE
                cots_pagina = cots_filtradas[inicio:fin]

                cols_header = st.columns([1, 2, 1.4, 1, 1.4])
                headers = ["Código", "Cliente", "Estado", "Monto", "Acción"]
                for i, h in enumerate(headers):
                    cols_header[i].markdown(f"**{h}**")

                for idx_c, c in enumerate(cots_pagina):
                    id_cot_full = str(c.get("id_cotizacion", ""))
                    codigo = id_cot_full[:8]
                    cliente = f"{c.get('cliente_nombre', '')} {c.get('cliente_apellido', '')}".strip(
                    ) or "Sin cliente"
                    estado = c.get("estado_caja") or "—"
                    monto = c.get("monto_cotizado", 0)

                    cols = st.columns([1, 2, 1.4, 1, 1.4], vertical_alignment="center")
                    cols[0].markdown(f"C-{codigo}")
                    cols[1].markdown(f"{_e(cliente)}")
                    cols[2].markdown(estado_badge(estado), unsafe_allow_html=True)
                    cols[3].markdown(f"**{clp(monto)}**")
                    with cols[4]:
                        if st.button("Abrir →", key=f"abrir_tabla_{codigo}_{idx_c}_{st.session_state.cot_page}", width='stretch', type="secondary"):
                            st.session_state.id_cotizacion_abierta = id_cot_full
                            st.session_state.cotizacion_estado = "ficha"
                            st.session_state.pop(f"_vh_aplicado_{id_cot_full}", None)
                            _reset_formularios_ficha()
                            st.rerun()

                # Paginación inferior
                inicio_mostrar = inicio + 1
                fin_mostrar = min(fin, len(cots_filtradas))
                col_pag_info, col_pag_btns = st.columns([2, 1])
                with col_pag_info:
                    st.markdown(
                        f'<div style="color:#a1a1aa;font-size:0.75rem;">'
                        f'Mostrando {inicio_mostrar}–{fin_mostrar} de {len(cots_filtradas)} registros</div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(
                        f'<div style="color:#a1a1aa;font-size:0.75rem;">'
                        f'Página {st.session_state.cot_page} de {total_paginas}</div>',
                        unsafe_allow_html=True,
                    )
                with col_pag_btns:
                    col_ant, col_sig = st.columns(2)
                    with col_ant:
                        if st.button("← Anterior", key="cot_pag_ant", disabled=(st.session_state.cot_page <= 1), width='stretch'):
                            st.session_state.cot_page -= 1
                            st.rerun()
                    with col_sig:
                        if st.button("Siguiente →", key="cot_pag_sig", disabled=(st.session_state.cot_page >= total_paginas), width='stretch'):
                            st.session_state.cot_page += 1
                            st.rerun()
        else:
            alert("No hay cotizaciones registradas.", "warning")

    # ============================================================
    # ESTADO 2: FORMULARIO DE CREACIÓN (3 pasos) - Layout 70/30
    # ============================================================
    elif st.session_state.cotizacion_estado == "crear":
        pagina_header("Nueva Cotización", "Crea un cliente, diseña el tatuaje y genera la cotización en tres pasos.")
 
        paso = st.session_state.cotizacion_paso
 
        col_izquierda, col_derecha = st.columns([7, 3])
 
        # ---------- COLUMNA DERECHA: Card fija ----------
        with col_derecha:
            with st.container(border=True):
                st.markdown(
                    '<div class="cot-sidebar-elevada" style="background-color:#151E2E !important;border:1px solid rgba(148,163,184,0.35) !important;border-radius:12px !important;padding:1.25rem !important;box-shadow:0 8px 24px rgba(0,0,0,0.35) !important;">'
                    '<div style="font-size:0.78rem;color:var(--accent-color);text-transform:uppercase;font-weight:700;letter-spacing:0.05em;margin-bottom:0.65rem;">Sin apuro por la fecha</div>'
                    '<div style="display:grid;grid-template-columns:auto 1fr;gap:0.5rem 1rem;margin-bottom:0.5rem;">'
                    '<div style="color:#a1a1aa;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.04em;">Estado</div>'
                    '<div style="color:#ffffff;font-weight:600;">Solo cotizando</div>'
                    '<div style="color:#a1a1aa;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.04em;">Fecha</div>'
                    '<div style="color:#ffffff;font-weight:600;">No requerida</div>'
                    '<div style="color:#a1a1aa;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.04em;">Pago</div>'
                    '<div style="color:#ffffff;font-weight:600;">No requerido</div>'
                    '</div>'
                    '<div style="color:#ffffff;margin-top:0.75rem;">Después de guardar podrás registrar un abono y elegir un bloque libre.<br>La confirmación requiere un abono mínimo de $20.000.</div>'
                    '</div>',
                    unsafe_allow_html=True,
                )
        # ---------- COLUMNA IZQUIERDA: Formulario ----------
        with col_izquierda:
            # ----- PASO 1: CLIENTE -----
            if paso == 1:
                st.markdown('<div class="cot-card-title">01 Cliente</div>', unsafe_allow_html=True)
                st.markdown('<div class="cot-card-subtitle">Nombre, apellido, teléfono y correo son obligatorios.</div>', unsafe_allow_html=True)

                n = st.session_state.get("wizard_cli_reset", 0)

                busca_cliente = st.text_input(
                    "Buscar cliente existente (nombre, apellido o teléfono)",
                    key=f"wizard_busca_cliente_{n}",
                    placeholder="Ej: Antonia Lagos o +56912345678",
                )

                sugerencias = []
                if busca_cliente and len(busca_cliente) >= 2:
                    try:
                        with get_db() as db:
                            clientes_todos = clientes_svc.obtener_clientes(db, user) or []
                    except Exception:
                        clientes_todos = []
                    for c in clientes_todos:
                        nombre_completo = f"{c.get('nombre','')} {c.get('apellido','')}".strip()
                        telefono = c.get("telefono") or ""
                        if busca_cliente.lower() in nombre_completo.lower() or busca_cliente in telefono:
                            sugerencias.append(c)
                if sugerencias:
                    st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:0.5rem;">Clientes encontrados</div>', unsafe_allow_html=True)
                    for sug in sugerencias[:5]:
                        nombre_sug = f"{sug.get('nombre','')} {sug.get('apellido','')}".strip()
                        telefono_sug = sug.get("telefono") or "—"
                        col_sug, col_btn = st.columns([4, 1])
                        with col_sug:
                            st.markdown(
                                f'<div style="color:#c9d1d9;font-size:0.85rem;">{nombre_sug}</div>'
                                f'<div style="color:#8b949e;font-size:0.7rem;">{telefono_sug}</div>',
                                unsafe_allow_html=True,
                            )
                        with col_btn:
                            if st.button("Seleccionar", key=f"sel_cliente_{sug.get('id_cliente')}_{n}", width="stretch", type="secondary"):
                                st.session_state.wizard_cliente_existente = dict(sug)
                                st.session_state.id_cliente = sug["id_cliente"]
                                st.session_state.cliente_nombre = nombre_sug
                                for k in (
                                    "wizard_cli_nombre",
                                    "wizard_cli_apellido",
                                    "wizard_cli_telefono",
                                    "wizard_cli_correo",
                                    "wizard_cli_medio",
                                    "wizard_cli_instagram",
                                "wizard_cli_sexo",
                                "wizard_cli_edad",
                                "wizard_cli_nacimiento",
                                "wizard_cli_autorizacion",
                                "wizard_cli_ciudad",
                                "wizard_busca_cliente",
                                ):
                                    st.session_state.pop(k, None)
                                st.session_state.cotizacion_paso = 2
                                st.rerun()

                wizard_cliente_existente = st.session_state.get("wizard_cliente_existente") or {}
                cliente_existente = st.session_state.get("id_cliente") is not None

                if cliente_existente:
                    alert(
                        f"Se usará el cliente existente: {st.session_state.get('cliente_nombre', '')}. "
                        "Los campos de contacto están bloqueados; no se pueden editar en este paso.",
                        "warning",
                    )

                es_menor = st.session_state.get("wizard_cli_es_menor", False)

                with st.form("form_cliente_wizard"):
                    col_nom, col_ape = st.columns(2)
                    with col_nom:
                        nombre = st.text_input(
                            "Nombre *",
                            max_chars=50,
                            key=f"wizard_cli_nombre_{n}",
                            value=wizard_cliente_existente.get("nombre", ""),
                            disabled=cliente_existente,
                        )
                    with col_ape:
                        apellido = st.text_input(
                            "Apellido *",
                            max_chars=50,
                            key=f"wizard_cli_apellido_{n}",
                            value=wizard_cliente_existente.get("apellido", ""),
                            disabled=cliente_existente,
                        )

                    col_tel, col_correo = st.columns(2)
                    with col_tel:
                        telefono = st.text_input(
                            "Teléfono/WhatsApp *",
                            placeholder="+56912345678",
                            key=f"wizard_cli_telefono_{n}",
                            value=wizard_cliente_existente.get("telefono", ""),
                            disabled=cliente_existente,
                        )
                        if telefono and not cliente_existente:
                            if telefono_valido(telefono):
                                estado_campo("Formato válido: 8 a 15 dígitos, con + opcional.", True)
                            else:
                                estado_campo("Teléfono inválido. Usa solo números y un + inicial opcional.", False)
                    with col_correo:
                        correo = st.text_input(
                            "Correo electrónico *",
                            placeholder="usuario@dominio.cl",
                            key=f"wizard_cli_correo_{n}",
                            value=wizard_cliente_existente.get("correo", ""),
                            disabled=cliente_existente,
                        )
                        if correo and not cliente_existente:
                            if correo_valido(correo):
                                estado_campo("Formato de correo válido.", True)
                            else:
                                estado_campo("Correo inválido. Ejemplo: usuario@dominio.cl", False)

                    medio = st.selectbox(
                        "Medio de contacto (opcional)",
                        ["Instagram", "WhatsApp", "Recomendación"],
                        index=None,
                        placeholder="Elige una opción",
                        key=f"wizard_cli_medio_{n}",
                        disabled=cliente_existente,
                    )

                    col_a1, col_a2 = st.columns(2, vertical_alignment="top")
                    with col_a1:
                        instagram = st.text_input(
                            "Instagram (opcional)",
                            placeholder="@usuario",
                            key=f"wizard_cli_instagram_{n}",
                            value=wizard_cliente_existente.get("instagram", "") or "",
                            disabled=cliente_existente,
                        )
                    with col_a2:
                        sexo_opciones = list(SEXOS)
                        sexo_index = None
                        if wizard_cliente_existente.get("sexo") and wizard_cliente_existente.get("sexo") in sexo_opciones:
                            sexo_index = sexo_opciones.index(wizard_cliente_existente.get("sexo"))
                        sexo = st.selectbox(
                            "Sexo (opcional)",
                            sexo_opciones,
                            index=sexo_index,
                            placeholder="Elige una opción",
                            key=f"wizard_cli_sexo_{n}",
                            disabled=cliente_existente,
                        )

                    col_b1, col_b2 = st.columns(2, vertical_alignment="top")
                    with col_b1:
                        if es_menor:
                            fecha_nacimiento = st.date_input(
                                "Fecha de nacimiento *",
                                value=None,
                                min_value=date(1900, 1, 1),
                                max_value=hoy_chile(),
                                key=f"wizard_cli_nacimiento_{n}",
                                format="DD/MM/YYYY",
                                disabled=cliente_existente,
                            )
                        else:
                            fecha_nacimiento = st.date_input(
                                "Fecha de nacimiento (opcional)",
                                value=None,
                                min_value=date(1900, 1, 1),
                                max_value=hoy_chile(),
                                key=f"wizard_cli_nacimiento_{n}",
                                format="DD/MM/YYYY",
                                disabled=cliente_existente,
                            )
                    with col_b2:
                        ciudad_opciones = list(CIUDADES)
                        ciudad_index = None
                        if wizard_cliente_existente.get("ciudad") and wizard_cliente_existente.get("ciudad") in ciudad_opciones:
                            ciudad_index = ciudad_opciones.index(wizard_cliente_existente.get("ciudad"))
                        ciudad = st.selectbox(
                            "Ciudad (opcional)",
                            ciudad_opciones,
                            index=ciudad_index,
                            placeholder="Elige una opción",
                            key=f"wizard_cli_ciudad_{n}",
                            disabled=cliente_existente,
                        )

                    es_menor = st.checkbox(
                        "El cliente es menor de edad y cuenta con autorización del tutor",
                        key="wizard_cli_es_menor",
                        disabled=cliente_existente,
                    )
                    autorizacion_tutor = es_menor

                    col_btn1, col_btn2, col_btn3 = st.columns(3)
                    hay_cliente_cargado = st.session_state.get("id_cliente") is not None or st.session_state.get("wizard_cliente_existente") is not None
                    with col_btn1:
                        if cliente_existente:
                            continuar = st.form_submit_button(
                                "Continuar al diseño", type="primary", width="stretch"
                            )
                        else:
                            submitted = st.form_submit_button(
                                "Guardar Cliente y Siguiente", type="primary", width="stretch"
                            )
                    with col_btn2:
                        cancelar = False
                        if hay_cliente_cargado:
                            limpiar = st.form_submit_button(
                                "Limpiar y buscar otro", type="secondary", width="stretch", on_click=_limpiar_cliente
                            )
                        else:
                            cancelar = st.form_submit_button(
                                "Cancelar", type="secondary", width="stretch"
                            )
                    with col_btn3:
                        st.empty()

                    if cliente_existente:
                        if continuar:
                            st.session_state.cotizacion_paso = 2
                            st.rerun()
                    else:
                        if submitted:
                            errores = validar_cliente(
                                nombre, apellido, telefono, correo, instagram or None
                            )
                            if es_menor and fecha_nacimiento is None:
                                errores.append(
                                    "Si el cliente es menor de edad, debes ingresar su fecha de nacimiento."
                                )
                            else:
                                edad = (
                                    calcular_edad(fecha_nacimiento, hoy=hoy_chile())
                                    if fecha_nacimiento is not None
                                    else None
                                )
                                autorizacion_tutor_final = (
                                    autorizacion_tutor if es_menor else False
                                )
                                if fecha_nacimiento is not None:
                                    try:
                                        validar_mayoria_edad(
                                            fecha_nacimiento,
                                            autorizacion_tutor_final,
                                            hoy=hoy_chile(),
                                        )
                                    except ValueError as e:
                                        errores.append(str(e))
                            if errores:
                                alert("<br>".join(errores), "error")
                            else:
                                telefono = normalizar_telefono(telefono)
                                try:
                                    with get_db() as db:
                                        clientes_existentes = clientes_svc.obtener_clientes(db, user)
                                except Exception:
                                    clientes_existentes = []
                                    alert("No se pudo conectar con la base de datos para verificar clientes existentes.", "error")
                                    clientes_existentes = []

                                cliente_encontrado = None
                                for c in (clientes_existentes or []):
                                    if c.get("correo") == correo or c.get("telefono") == telefono:
                                        cliente_encontrado = c
                                        break

                                if cliente_encontrado:
                                    st.session_state.wizard_cliente_existente = dict(cliente_encontrado)
                                    st.session_state.id_cliente = cliente_encontrado["id_cliente"]
                                    st.session_state.cliente_nombre = f"{cliente_encontrado.get('nombre', '')} {cliente_encontrado.get('apellido', '')}"
                                    alert(f"Cliente ya existente: {st.session_state.cliente_nombre}. Los campos de contacto quedan bloqueados.", "warning")
                                    st.rerun()
                                else:
                                    st.session_state.id_cliente = None
                                    st.session_state.wizard_cliente_existente = {
                                        "nombre": nombre,
                                        "apellido": apellido,
                                        "telefono": telefono,
                                        "correo": correo,
                                        "instagram": instagram or None,
                                        "sexo": sexo or None,
                                        "edad": edad,
                                        "fecha_nacimiento": fecha_nacimiento,
                                        "autorizacion_tutor": autorizacion_tutor_final,
                                        "ciudad": ciudad or None,
                                        "medio_contacto": medio or None,
                                    }
                                    st.session_state.cliente_nombre = f"{nombre} {apellido}".strip()
                                    st.session_state.cotizacion_paso = 2
                                    alert("Cliente listado. Continuando con el tatuaje...", "success")
                                    st.rerun()

                        if cancelar:
                            st.session_state.cotizacion_estado = "listado"
                            st.rerun()
 
            # ----- PASO 2: DISEÑO Y PRESUPUESTO -----
            elif paso == 2:
                st.markdown('<div class="cot-card-title">02 Diseño y presupuesto</div>', unsafe_allow_html=True)
                st.markdown('<div class="cot-card-subtitle">Estilo, zona del cuerpo y tamaño son obligatorios.</div>', unsafe_allow_html=True)
 
                st.markdown(
                    f'<div style="color:#c9d1d9;font-size:0.875rem;margin-bottom:1rem;">Cliente: <b style="color:#ffffff;">{st.session_state.get("cliente_nombre", "")}</b></div>',
                    unsafe_allow_html=True,
                )
 
                with st.form("form_tat"):
                    col_est, col_zon = st.columns(2)
                    with col_est:
                        estilo = st.selectbox(
                            "Estilo *",
                            ["Anime", "Tradicional", "Fineline", "Blackwork", "Realismo"],
                            index=None,
                            placeholder="Elige una opción",
                            key="wizard_tat_estilo",
                        )
                    with col_zon:
                        zona = st.selectbox(
                            "Zona del cuerpo *",
                            ["Brazo", "Antebrazo", "Pierna", "Espalda", "Pecho", "Costillas"],
                            index=None,
                            placeholder="Elige una opción",
                            key="wizard_tat_zona",
                        )
 
                    col_tam, col_mon = st.columns(2)
                    with col_tam:
                        tamano = st.selectbox(
                            "Tamaño *",
                            ["Pequeño (<5cm)", "Mediano (5-15cm)", "Grande (>15cm)"],
                            index=None,
                            placeholder="Elige una opción",
                            key="wizard_tat_tamano",
                        )
                    with col_mon:
                        monto_actual = st.session_state.get("wizard_cot_monto")
                        if monto_actual is not None and monto_actual < MONTO_COTIZADO_MINIMO:
                            st.session_state.wizard_cot_monto = MONTO_COTIZADO_MINIMO
                        monto = st.number_input(
                            "Monto Cotizado (CLP) *",
                            min_value=MONTO_COTIZADO_MINIMO,
                            value=MONTO_COTIZADO_MINIMO,
                            step=INCREMENTO_MONTO_COTIZADO,
                            key="wizard_cot_monto",
                        )
                        st.markdown(f'<div style="color:#8b949e;font-size:0.7rem;">→ {clp(monto)}</div>', unsafe_allow_html=True)

                    categoria_opt = st.selectbox(
                        "Categoría (opcional)", [c for c in CATEGORIAS if c and str(c).strip()],
                        index=None,
                        placeholder="Elige una opción",
                        key="wizard_opt_categoria",
                    )
                    observaciones = st.text_area(
                        "Observaciones (opcional)",
                        max_chars=500,
                        key="wizard_opt_obs",
                        help="Si el estilo o la categoría no están en la lista, anótalo aquí. También puedes agregar cualquier otro detalle.",
                    )

                    responsable_nombre = user.get("nombre")
                    responsable_id = user.get("id_usuario")
                    st.markdown(
                        '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;margin-top:0.5rem;">Responsable (sesión actual)</div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(
                        f'<div style="color:#ffffff;font-weight:600;">{_e(responsable_nombre)}</div>',
                        unsafe_allow_html=True,
                    )

                    col_btn1, col_btn2, col_btn3 = st.columns(3)
                    with col_btn1:
                        submitted = st.form_submit_button("Guardar Tatuaje y Siguiente", type="primary", width="stretch")
                    with col_btn2:
                        atras = st.form_submit_button("Volver al Cliente", type="secondary", width="stretch")
                    with col_btn3:
                        cancelar = st.form_submit_button("Cancelar", type="secondary", width="stretch")

                    if submitted:
                        if not monto_cotizado_valido(monto):
                            alert(
                                "El monto cotizado debe ser desde $20.000 y avanzar en incrementos de $5.000.",
                                "error",
                            )
                        elif not estilo or not zona or not tamano:
                            alert("Elige una opción en cada campo obligatorio.", "error")
                        elif not responsable_nombre or not responsable_id:
                            alert("No se pudo reconocer tu cuenta como responsable. Cierra sesión e ingresa nuevamente.", "error")
                        else:
                            st.session_state.wizard_datos_tatuaje = {
                                "estilo": estilo,
                                "zona_cuerpo": zona,
                                "tamano": tamano,
                                "categoria": categoria_opt or None,
                            }
                            st.session_state.wizard_cot_monto_valor = monto
                            st.session_state.wizard_cot_responsable = responsable_nombre
                            st.session_state.wizard_cot_responsable_id = responsable_id
                            st.session_state.cotizacion_paso = 3
                            st.rerun()
 
                    if atras:
                        st.session_state.cotizacion_paso = 1
                        st.rerun()
 
                    if cancelar:
                        st.session_state.cotizacion_estado = "listado"
                        st.rerun()
 
            # ----- PASO 3: INFORMACIÓN OPCIONAL -----
            elif paso == 3:
                st.markdown('<div class="cot-card-title">03 Resumen y confirmación</div>', unsafe_allow_html=True)
 
                cliente_guardado = st.session_state.get("wizard_cliente_existente") or {}
                tatuaje_guardado = st.session_state.get("wizard_datos_tatuaje") or {}
                nombre_cli = st.session_state.get("cliente_nombre", "")
                if not nombre_cli:
                    nombre_cli = (
                        f'{cliente_guardado.get("nombre", "")} '
                        f'{cliente_guardado.get("apellido", "")}'
                    ).strip()
                nombre_tat = st.session_state.get("wizard_cot_responsable") or st.session_state.get("user", {}).get("nombre", "")

                estilo_resumen = tatuaje_guardado.get("estilo") or ""
                zona_resumen = tatuaje_guardado.get("zona_cuerpo") or ""
                tamano_resumen = tatuaje_guardado.get("tamano") or ""
                categoria_resumen = (
                    st.session_state.get("wizard_opt_categoria")
                    or tatuaje_guardado.get("categoria")
                    or ""
                )
                observaciones = st.session_state.get("wizard_opt_obs") or ""
                total_pagado = 0
                if total_pagado == 0:
                    estado_caja = "Solo cotizando"
                elif total_pagado < 20000:
                    estado_caja = "Abono pendiente"
                else:
                    estado_caja = "Abonado/confirmado"

                col_resumen = st.columns(1)
                with col_resumen[0]:
                    filas = [
                        ("Cliente", nombre_cli),
                        ("Responsable", nombre_tat),
                        ("Estilo", estilo_resumen),
                        ("Zona del cuerpo", zona_resumen),
                        ("Tamaño", tamano_resumen),
                        ("Monto cotizado", clp(st.session_state.get('wizard_cot_monto_valor', 0))),
                        ("Fecha", date.today().strftime('%d-%m-%Y')),
                    ]
                    if categoria_resumen:
                        filas.append(("Categoría", categoria_resumen))
                    if observaciones:
                        filas.append(("Observaciones", observaciones))
                    filas_html = "".join(
                        f'<div style="display:flex;justify-content:space-between;margin-top:0.25rem;"><span style="color:#a1a1aa;">{etiqueta}</span><span style="color:#ffffff;font-weight:600;">{_e(valor)}</span></div>'
                        for etiqueta, valor in filas
                    )
                    st.markdown(
                        f"""
                        <div style="border:1px solid rgba(255,255,255,0.08);border-radius:8px;padding:1rem;">
                            <div style="color:#ffffff;font-weight:700;margin-bottom:0.75rem;">Resumen de cotización</div>
                            {filas_html}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                st.markdown('<div style="height:1rem;"></div>', unsafe_allow_html=True)

                col_btn1, col_btn2, col_btn3 = st.columns(3)
                with col_btn1:
                    atras = st.button("Volver al Tatuaje", key="wizard_opt_atras", type="secondary", width="stretch")
                with col_btn2:
                    pass
                with col_btn3:
                    guardar = st.button("✓ Guardar Cotización", type="primary", key="wizard_opt_guardar", width="stretch")
 
                if atras:
                    st.session_state.cotizacion_paso = 2
                    st.rerun()
 
                if guardar:
                    id_cliente = st.session_state.get("id_cliente")
                    nombre_tat = st.session_state.get("wizard_cot_responsable") or st.session_state.get("user", {}).get("nombre", "")
                    responsable_id = st.session_state.get("wizard_cot_responsable_id") or st.session_state.get("user", {}).get("id_usuario", "")

                    if not all(
                        cliente_guardado.get(campo)
                        for campo in ("nombre", "apellido", "telefono", "correo")
                    ):
                        alert("No se encontraron los datos obligatorios del cliente. Vuelve al paso 1 y guárdalos nuevamente.", "error")
                    elif not all(
                        tatuaje_guardado.get(campo)
                        for campo in ("estilo", "zona_cuerpo", "tamano")
                    ):
                        alert("No se encontraron los datos obligatorios del tatuaje. Vuelve al paso 2 y guárdalos nuevamente.", "error")
                    elif not nombre_tat or not responsable_id:
                        alert("Falta el responsable (tatuador). Vuelve al paso 2.", "error")
                    else:
                        try:
                            datos_cliente = SimpleNamespace(
                                id_cliente=id_cliente,
                                nombre=cliente_guardado["nombre"],
                                apellido=cliente_guardado["apellido"],
                                telefono=cliente_guardado["telefono"],
                                correo=cliente_guardado["correo"],
                                instagram=cliente_guardado.get("instagram"),
                                sexo=cliente_guardado.get("sexo"),
                                edad=cliente_guardado.get("edad"),
                                fecha_nacimiento=cliente_guardado.get("fecha_nacimiento"),
                                autorizacion_tutor=cliente_guardado.get("autorizacion_tutor", False),
                                ciudad=cliente_guardado.get("ciudad"),
                                medio_contacto=cliente_guardado.get("medio_contacto"),
                            )
                            datos_tatuaje = SimpleNamespace(
                                estilo=tatuaje_guardado["estilo"],
                                categoria=st.session_state.get("wizard_opt_categoria") or None,
                                zona_cuerpo=tatuaje_guardado["zona_cuerpo"],
                                tamano=tatuaje_guardado["tamano"],
                            )
                            datos_cotizacion = SimpleNamespace(
                                id_tatuador=responsable_id,
                                rol_usuario=user.get("rol"),
                                monto_cotizado=st.session_state.get("wizard_cot_monto_valor", 0),
                                estado_caja=estado_caja,
                                observaciones=observaciones or None,
                                resultado_encuesta=None,
                            )
                            with get_db() as db:
                                res = cotizaciones_svc.crear_cotizacion_completa(
                                    db, datos_cliente, datos_tatuaje, datos_cotizacion,
                                    id_cliente_existente=st.session_state.get("id_cliente"),
                                )
                            alert(f"Cotización creada: {res['id_cotizacion']}", "success")

                            st.session_state.id_cliente = res["id_cliente"]
                            st.session_state.id_tatuaje = res["id_tatuaje"]
                            st.session_state.id_cotizacion_abierta = str(res["id_cotizacion"])
                            st.session_state.cotizacion_estado = "ficha"

                            st.rerun()
                        except Exception as e:
                            alert(mensaje_error(e), "error")
 
    # ============================================================
    # ESTADO 3: FICHA OPERATIVA (misma pantalla, sin navegar)
    # ============================================================
    elif st.session_state.cotizacion_estado == "ficha" and st.session_state.id_cotizacion_abierta:
        id_cotizacion = st.session_state.id_cotizacion_abierta
        user = st.session_state.get("user")

        if st.session_state.get("_ficha_cotizacion_anterior") != str(id_cotizacion):
            st.session_state._ficha_cotizacion_anterior = str(id_cotizacion)
            _reset_formularios_ficha()
 
        try:
            with get_db() as db:
                citas_svc.marcar_citas_vencidas_atendidas(
                    db, user, id_cotizacion
                )
        except Exception as e:
            alert(f"No se pudo actualizar el estado de las citas vencidas: {mensaje_error(e)}", "error")

        try:
            detalle = cotizaciones_svc.obtener_detalle_cotizacion(id_cotizacion, user)
        except Exception as e:
            alert(mensaje_error(e), "error")
            detalle = None
 
        if not detalle:
            alert("Cotización no encontrada.", "error")
            st.session_state.cotizacion_estado = "listado"
            st.rerun()
 
        cot = detalle["cotizacion"]
        cli = detalle["cliente"]
        tat = detalle["tatuaje"]
        tatdor = detalle.get("tatuador", {})
 
        nombre_cliente = f"{cli.get('nombre') or ''} {cli.get('apellido') or ''}".strip() or "Sin cliente"
        monto_cotizado = cot.get("monto_cotizado") or 0
        pagos_lista = detalle.get("pagos", []) or []
        citas_lista = detalle.get("citas", []) or []
        total_pagado = sum(p.get("monto", 0) for p in pagos_lista)
        saldo_pendiente = monto_cotizado - total_pagado
        fecha_creado = cot.get("created_at")
        fecha_str = _formatear_fecha_chile(fecha_creado)
        responsable = tatdor.get("nombre") or "—"
        codigo = str(id_cotizacion)[:8]
 
        # Aplicar lógica de "vencidas → Atendida" igual que obtener_citas
        # (solo si no ya fue aplicado por el session state)
        if f"_vh_aplicado_{id_cotizacion}" not in st.session_state:
            with get_db() as db:
                citas_svc.marcar_citas_vencidas_atendidas(
                    db, user, id_cotizacion
                )
            st.session_state[f"_vh_aplicado_{id_cotizacion}"] = True

        citas_activas = [
            c for c in citas_lista
            if c.get("estado_cita") in ESTADOS_CITA_ACTIVA
        ]
        cita_agendada = None
        if citas_activas:
            # Tomar la de fecha más reciente
            cita_agendada = max(
                citas_activas,
                key=lambda c: str(c.get("fecha_cita", "")) + str(c.get("hora_bloque", "")),
            )
        tiene_sesion_atendida = any(
            c.get("estado_cita") == "Atendida" for c in citas_lista
        )

        # Lógica del botón: "Agregar sesión" si hay cita Atendida y no hay activa;
        # si no hay citas, "Agendar Cita". El abono no es requisito para agregar sesión.
        if not citas_activas and total_pagado >= ABONO_MINIMO:
            if tiene_sesion_atendida:
                texto_agendar = "Agregar sesión"
            else:
                texto_agendar = "Agendar Cita"
        else:
            texto_agendar = "Agendar Cita"

        # Estado real de la BD (sin estado_efectivo calculado)
        estado_real = cot.get("estado_caja") or "Solo cotizando"
 
        pagina_header(
            f"Cotización C-{codigo}",
            "",
        )

        # ---------- CABECERA ----------
        col_cli, col_cod = st.columns([2, 1], vertical_alignment="center")
        with col_cli:
            st.markdown(
                '<div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;letter-spacing:0.05em;">Cliente</div>'
                f'<div style="font-size:1.25rem;font-weight:700;color:#ffffff;">{_e(nombre_cliente)}</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                '<div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;">Estado comercial</div>'
                f'{estado_badge(estado_real)}',
                unsafe_allow_html=True,
            )
        with col_cod:
            st.markdown(
                '<div style="text-align:right;">'
                '<div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;">Código</div>'
                f'<div style="font-size:1rem;font-weight:600;color:#ffffff;">C-{codigo}</div>'
                '<div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;margin-top:0.25rem;">Registrada</div>'
                f'<div style="font-size:0.875rem;color:#ffffff;">{fecha_str}</div>'
                '<div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;margin-top:0.25rem;">Responsable</div>'
                f'<div style="font-size:0.875rem;color:#ffffff;font-weight:600;">{_e(responsable)}</div>'
                '</div>',
                unsafe_allow_html=True,
            )
 
        # ---------- KPIs ----------
        k1, k2, k3 = st.columns(3)
        with k1:
            kpi_card("Monto cotizado", clp(monto_cotizado))
            st.caption("Valor total de la cotización en CLP.")
        with k2:
            kpi_card("Pagos recibidos", clp(total_pagado))
            st.caption("Sumatoria de pagos registrados.")
        with k3:
            if estado_real == "Solo cotizando" and total_pagado == 0:
                saldo_mostrado = 0
                saldo_resena = "Sin deuda · aún sin aceptación ni abono"
            elif estado_real == "Cancelado":
                saldo_mostrado = 0
                saldo_resena = "Cotización cancelada"
            elif estado_real == "Abono pendiente":
                saldo_mostrado = saldo_pendiente
                if total_pagado >= 20000:
                    saldo_resena = "Abono mínimo cubierto · falta agendar cita"
                else:
                    saldo_resena = "Pendiente de completar abono mínimo ($20.000)"
            elif estado_real == "Finalizado":
                saldo_mostrado = saldo_pendiente
                saldo_resena = "Sin saldo pendiente" if saldo_pendiente == 0 else "Saldo pendiente de cobro"
            else:
                # Abonado/confirmado
                saldo_mostrado = saldo_pendiente
                saldo_resena = "Saldo restante por pagar del servicio"
            kpi_card("Saldo pendiente", clp(saldo_mostrado))
            st.caption(saldo_resena)
 
        # ---------- MENSAJE DE ESTADO ----------
        puede_agendar = (
            total_pagado >= ABONO_MINIMO
            and estado_real not in ("Cancelado", "Finalizado")
            and not citas_activas
        )
        if puede_agendar:
            alert(f"✅ Ya puedes {texto_agendar.lower()}.", "success")
        elif estado_real in ("Solo cotizando", "Abono pendiente") and total_pagado < ABONO_MINIMO:
            alert("El abono mínimo para confirmar la cita es $20.000.", "warning")

        if estado_real == "Solo cotizando":
            with st.container(border=True):
                acepto = st.checkbox(
                    "El cliente aceptó la cotización (pasar a Abono pendiente)",
                    key=f"chk_cliente_acepto_{id_cotizacion}",
                    value=False,
                )
                if acepto:
                    try:
                        with get_db() as db:
                            cotizaciones_svc.cambiar_estado_cotizacion(
                                db, id_cotizacion, "Abono pendiente", user
                            )
                        st.rerun()
                    except Exception as e:
                        alert(mensaje_error(e), "error")

        # ---------- BOTONES ----------
        if estado_real == "Cancelado":
            seguimientos_cot = detalle.get("seguimientos") or []
            cierre_info = next(
                (s for s in seguimientos_cot if s.get("id_motivo_cierre") is not None),
                seguimientos_cot[0] if seguimientos_cot else None,
            )
            motivo_txt = (cierre_info or {}).get("motivo_cierre") or "Sin motivo registrado"
            cerrado_por = (cierre_info or {}).get("usuario_confirma_nombre") or responsable
            fecha_cierre_raw = (cierre_info or {}).get("fecha_confirmado_envio") or (cierre_info or {}).get("fecha_generacion")
            fecha_cierre_txt = _formatear_fecha_chile(fecha_cierre_raw) if fecha_cierre_raw else "—"
            with st.container(border=True):
                st.markdown(
                    '<div style="font-size:0.75rem;color:#fca5a5;text-transform:uppercase;font-weight:700;margin-bottom:0.5rem;">Detalle de Cancelación</div>',
                    unsafe_allow_html=True,
                )
                col_mot, col_cer, col_fec = st.columns(3)
                with col_mot:
                    st.markdown(
                        '<div style="font-size:0.72rem;color:#a1a1aa;text-transform:uppercase;">Motivo</div>'
                        f'<div style="color:#ffffff;font-weight:600;">{_e(motivo_txt)}</div>',
                        unsafe_allow_html=True,
                    )
                with col_cer:
                    st.markdown(
                        '<div style="font-size:0.72rem;color:#a1a1aa;text-transform:uppercase;">Cerrado por</div>'
                        f'<div style="color:#ffffff;font-weight:600;">{_e(cerrado_por)}</div>',
                        unsafe_allow_html=True,
                    )
                with col_fec:
                    st.markdown(
                        '<div style="font-size:0.72rem;color:#a1a1aa;text-transform:uppercase;">Fecha</div>'
                        f'<div style="color:#ffffff;font-weight:600;">{_e(fecha_cierre_txt)}</div>',
                        unsafe_allow_html=True,
                    )

        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        acc1, acc2, acc3 = st.columns(3)
        with acc1:
            puede_abonar = estado_real not in ("Cancelado", "Finalizado")
            if st.button(
                "Registrar Pago",
                key="btn_registrar_abono",
                type="primary",
                width="stretch",
                disabled=not puede_abonar,
            ):
                st.session_state.mostrar_abono = True
                st.session_state.abono_monto_ficha = 20000
                st.session_state.abono_tipo_ficha = None
                st.rerun()
        with acc2:
            # Puede reservar si no hay cita activa y ya se pagó el abono mínimo
            puede_reservar = (
                total_pagado >= ABONO_MINIMO
                and estado_real not in ("Cancelado", "Finalizado")
                and not citas_activas
            )
            if st.button(
                texto_agendar,
                key="btn_agendar_cita",
                type="secondary",
                width="stretch",
                disabled=not puede_reservar,
            ):
                st.session_state.mostrar_agendar = True
                st.rerun()
        with acc3:
            if st.button("Volver al listado", key="btn_volver_listado", type="secondary", width="stretch"):
                st.session_state.cotizacion_estado = "listado"
                st.session_state.id_cotizacion_abierta = None
                st.session_state.cotizacion_paso = 1
                _reset_formularios_ficha()
                st.rerun()

        # Segunda fila de acciones
        b1, b2 = st.columns(2)
        with b1:
            if estado_real == "Abonado/confirmado" and not citas_activas:
                if st.button("Finalizar Cotización", key="btn_finalizar_cotizacion", type="secondary", width="stretch"):
                    st.session_state.mostrar_finalizar = True
                    st.rerun()
            else:
                st.button("Finalizar Cotización", key="btn_finalizar_cotizacion_disabled", type="secondary", width="stretch", disabled=True)
        with b2:
            if estado_real in ("Cancelado", "Finalizado"):
                st.button("Cancelar Cotización", key="btn_cancelar_cot_disabled", type="secondary", width="stretch", disabled=True)
            else:
                if st.button("Cancelar Cotización", key="btn_cancelar_cotizacion", type="secondary", width="stretch"):
                    st.session_state.mostrar_cancelar_cot = True
                    st.rerun()
 
        # ---------- EXPANDER: REGISTRAR ABONO ----------
        if st.session_state.get("mostrar_abono"):
            with st.expander("Registrar Abono", expanded=True):
                st.markdown(
                    f'<div style="font-weight:700;color:#ffffff;margin-bottom:0.5rem;">Cotización {codigo}</div>'
                    f'<div style="display:flex;justify-content:space-between;margin-bottom:0.25rem;">'
                    f'<span style="color:#a1a1aa;">Cliente:</span>'
                    f'<span style="color:#ffffff;font-weight:600;">{nombre_cliente}</span>'
                    f'</div>'
                    f'<div style="display:flex;justify-content:space-between;margin-bottom:0.25rem;">'
                    f'<span style="color:#a1a1aa;">Monto cotizado:</span>'
                    f'<span style="color:#ffffff;font-weight:600;">{clp(monto_cotizado)}</span>'
                    f'</div>'
                    f'<div style="display:flex;justify-content:space-between;margin-bottom:0.25rem;">'
                    f'<span style="color:#a1a1aa;">Pagos recibidos:</span>'
                    f'<span style="color:#00d084;font-weight:600;">{clp(total_pagado)}</span>'
                    f'</div>'
                    f'<div style="display:flex;justify-content:space-between;margin-bottom:0;">'
                    f'<span style="color:#a1a1aa;">Saldo pendiente:</span>'
                    f'<span style="color:var(--accent-color);font-weight:600;">{clp(saldo_pendiente)}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
 
                if saldo_pendiente <= 0:
                    alert("La cotización no tiene saldo pendiente.", "warning")
                else:
                    col_monto, col_tipo = st.columns(2)
                    with col_tipo:
                        tipo_pago = st.selectbox(
                            "Tipo de Pago",
                            ["Abono", "Saldo", "Nuevo Abono"],
                            index=None,
                            placeholder="Elige una opción",
                            key="abono_tipo_ficha",
                        )

                    monto_minimo = 1 if tipo_pago == "Saldo" else 20000
                    # Asegurar valor por defecto en session_state
                    if "abono_monto_ficha" not in st.session_state:
                        st.session_state.abono_monto_ficha = min(20000, int(saldo_pendiente))
                    elif st.session_state.abono_monto_ficha > saldo_pendiente:
                        st.session_state.abono_monto_ficha = int(saldo_pendiente)

                    with col_monto:
                        monto_pago = st.number_input(
                            "Monto (CLP)",
                            min_value=min(monto_minimo, int(saldo_pendiente)),
                            max_value=int(saldo_pendiente),
                            step=5000,
                            key="abono_monto_ficha",
                        )
                        if tipo_pago == "Saldo":
                            st.caption("El saldo puede ser menor a $20.000.")
                        else:
                            st.markdown(
                                '<div style="color:#a1a1aa;font-size:0.8rem;margin-top:0.25rem;">'
                                'Abono: desde $20.000, con aumentos de $5.000.'
                                '</div>',
                                unsafe_allow_html=True,
                            )

                    if st.button("Registrar Abono", key="btn_guardar_abono_ficha", type="primary", width="stretch"):
                        if tipo_pago is None:
                            alert("Elige una opción para el tipo de pago.", "error")
                        elif monto_pago > saldo_pendiente:
                            alert("El pago no puede superar el saldo pendiente (" + clp(saldo_pendiente) + ").", "error")
                        elif tipo_pago in ("Abono", "Nuevo Abono") and monto_pago < 20000:
                            alert("El abono mínimo para confirmar la cita es $20.000.", "error")
                        elif tipo_pago == "Saldo" and monto_pago <= 0:
                            alert("El monto de saldo debe ser mayor a 0.", "error")
                        else:
                            try:
                                datos = SimpleNamespace(
                                    id_cotizacion=id_cotizacion,
                                    monto=monto_pago,
                                    tipo_pago=tipo_pago,
                                    id_usuario_registra=id_usuario,
                                )
                                with get_db() as db:
                                    pagos_svc.registrar_pago(db, datos, id_usuario)
                                st.session_state.mostrar_abono = False
                                st.rerun()
                            except Exception as e:
                                alert(mensaje_error(e), "error")
 
        # ---------- EXPANDER: AGENDAR CITA ----------
        if st.session_state.get("mostrar_agendar"):
            puede_reservar_bloque = (
                total_pagado >= ABONO_MINIMO
                and estado_real not in ("Cancelado", "Finalizado")
                and not citas_activas
            )

            with st.expander(texto_agendar, expanded=True):
                st.markdown(
                    f'<div style="font-weight:700;color:#ffffff;margin-bottom:0.5rem;">Agendar Cita - Cotización {codigo}</div>'
                    f'<div style="display:flex;justify-content:space-between;margin-bottom:0.25rem;">'
                    f'<span style="color:#a1a1aa;">Cliente:</span>'
                    f'<span style="color:#ffffff;font-weight:600;">{nombre_cliente}</span>'
                    f'</div>'
                    f'<div style="display:flex;justify-content:space-between;margin-bottom:0.25rem;">'
                    f'<span style="color:#a1a1aa;">Saldo pendiente:</span>'
                    f'<span style="color:#ffffff;font-weight:600;">{clp(saldo_pendiente)}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

                if not puede_reservar_bloque:
                    alert("El abono mínimo para agendar es $20.000.", "error")
                elif cita_agendada:
                    alert("Esta cotización ya tiene una cita agendada.", "error")
                else:
                    id_tatuador = cot.get("id_tatuador")
                    fecha_base = st.session_state.get(
                        "agendar_fecha_ficha",
                        st.session_state.get("agendar_fecha_seleccionada", hoy_chile()),
                    )
                    if isinstance(fecha_base, str):
                        fecha_base = date.fromisoformat(fecha_base[:10])
                    elif not isinstance(fecha_base, date):
                        fecha_base = hoy_chile()
                    if fecha_base < hoy_chile():
                        fecha_base = hoy_chile()
                    st.session_state["agendar_fecha_seleccionada"] = fecha_base.isoformat()
                    bloques_libres = []
                    try:
                        with get_db() as db:
                            bloques_libres = citas_svc.obtener_bloques_libres(db, fecha_base, id_tatuador)
                    except Exception:
                        bloques_libres = []

                    col_fecha, col_bloque = st.columns(2)
                    with col_fecha:
                        fecha_cita = st.date_input(
                            "Fecha *",
                            min_value=hoy_chile(),
                            value=fecha_base,
                            key="agendar_fecha_ficha",
                        )
                    st.session_state["agendar_fecha_seleccionada"] = fecha_cita.isoformat()
                    bloques_libres = []
                    try:
                        with get_db() as db:
                            bloques_libres = citas_svc.obtener_bloques_libres(db, fecha_cita, id_tatuador)
                    except Exception:
                        bloques_libres = []

                    if fecha_cita in FERIADOS:
                        alert("Esa fecha es feriado. Elige otro día.", "warning")
                    bloques_libres = filtrar_bloques_agendables(fecha_cita, bloques_libres, ahora_chile())
                    if not bloques_libres:
                        alert("No hay bloques disponibles ese día (hora pasada o agenda completa).", "warning")

                    with st.form("form_agendar_ficha"):
                        with col_bloque:
                            hora_bloque = st.selectbox(
                                "Bloque *",
                                bloques_libres,
                                key="agendar_bloque_ficha",
                                index=None,
                                placeholder="Elige una opción",
                            )
                        if hora_bloque is None:
                            alert("Elige una opción.", "warning")

                        st.markdown(
                            f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;margin-top:0.5rem;">Responsable (Tatuador)</div>', unsafe_allow_html=True
                        )
                        st.markdown(f'<div style="color:#ffffff;font-weight:600;">{responsable}</div>', unsafe_allow_html=True)

                        if st.form_submit_button("Agendar Cita", type="primary", width="stretch"):
                            if hora_bloque is None:
                                alert("Elige una opción.", "error")
                            else:
                                try:
                                    st.session_state.agendar_fecha_seleccionada = str(fecha_cita)
                                    datos = SimpleNamespace(
                                        id_cotizacion=id_cotizacion,
                                        fecha_cita=str(fecha_cita),
                                        hora_bloque=hora_bloque,
                                        id_tatuador=id_tatuador,
                                        id_motivo=None,
                                        estado_cita="Agendada",
                                    )
                                    with get_db() as db:
                                        citas_svc.crear_cita(db, datos, user)
                                    st.session_state.mostrar_agendar = False
                                    st.rerun()
                                except Exception as e:
                                    alert(mensaje_error(e), "error")
        # ---------- EXPANDER: CANCELAR CITA ----------

        # ---------- EXPANDER: CANCELAR COTIZACIÓN ----------

        # ---------- EXPANDER: CANCELAR COTIZACIÓN ----------
        if st.session_state.get("mostrar_cancelar_cot"):
            with st.expander("Cancelar Cotización", expanded=True):
                st.markdown(
                    f'<div style="font-weight:700;color:#ffffff;margin-bottom:0.5rem;">Confirmar Cancelación de Cotización</div>'
                    f'<div style="color:var(--accent-color);font-size:0.875rem;">'
                    f'<b>Advertencia:</b> Al cancelar, el estado cambiará a <b>Cancelado</b> y no se podrán registrar nuevos pagos ni citas.'
                    f'</div>',
                    unsafe_allow_html=True,
                )

                confirma = st.checkbox("Confirmo la cancelación", key="chk_confirma_cancelar_cot")

                if st.button("Cancelar Cotización", key="btn_confirma_cancelar_cot", type="primary", width="stretch", disabled=not confirma):
                    try:
                        with get_db() as db:
                            cotizaciones_svc.cancelar_cotizacion(db, id_cotizacion, user)
                        st.session_state.mostrar_cancelar_cot = False
                        st.rerun()
                    except Exception as e:
                        alert(mensaje_error(e), "error")

        # ---------- EXPANDER: FINALIZAR COTIZACIÓN ----------
        if st.session_state.get("mostrar_finalizar"):
            with st.expander("Finalizar Cotización", expanded=True):
                st.markdown(
                    f'<div style="font-weight:700;color:#ffffff;margin-bottom:0.5rem;">Finalizar Cotización - {codigo}</div>',
                    unsafe_allow_html=True,
                )

                with st.form("form_finalizar_ficha"):
                    encuesta_val = st.number_input(
                        "Resultado Encuesta 1-5 (opcional)", min_value=1, max_value=5, value=None,
                        key="finalizar_encuesta_ficha",
                    )

                    if st.form_submit_button("Finalizar", type="primary", width="stretch"):
                        try:
                            with get_db() as db:
                                cotizaciones_svc.finalizar_cotizacion(
                                    db, id_cotizacion, resultado_encuesta=encuesta_val, user=user
                                )
                            st.session_state.mostrar_finalizar = False
                            st.rerun()
                        except Exception as e:
                            alert(mensaje_error(e), "error")

        # ---------- CLIENTE ----------
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        panel_title("Cliente")
        with st.container(border=True):
            col_cli1, col_cli2 = st.columns(2)
            with col_cli1:
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Nombre</div>'
                    f'<div style="color:#ffffff;font-weight:600;margin-top:0.15rem;">{_e(cli.get("nombre"))}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Teléfono</div>'
                    f'<div style="color:#ffffff;margin-top:0.15rem;">{_e(cli.get("telefono"))}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Instagram</div>'
                    f'<div style="color:#ffffff;margin-top:0.15rem;">{_e(cli.get("instagram"))}</div>',
                    unsafe_allow_html=True,
                )
            with col_cli2:
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Apellido</div>'
                    f'<div style="color:#ffffff;font-weight:600;margin-top:0.15rem;">{_e(cli.get("apellido"))}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Correo</div>'
                    f'<div style="color:#ffffff;margin-top:0.15rem;">{_e(cli.get("correo"))}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Ciudad</div>'
                    f'<div style="color:#ffffff;margin-top:0.15rem;">{_e(cli.get("ciudad"))}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Medio contacto</div>'
                    f'<div style="color:#ffffff;margin-top:0.15rem;">{_e(cli.get("medio_contacto"))}</div>',
                    unsafe_allow_html=True,
                )

        # ---------- DISEÑO ----------
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        panel_title("Diseño")
        with st.container(border=True):
            col_dis1, col_dis2 = st.columns(2)
            with col_dis1:
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Estilo</div>'
                    f'<div style="color:#ffffff;font-weight:600;margin-top:0.15rem;">{_e(tat.get("estilo"))}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Zona cuerpo</div>'
                    f'<div style="color:#ffffff;margin-top:0.15rem;">{_e(tat.get("zona_cuerpo"))}</div>',
                    unsafe_allow_html=True,
                )
            with col_dis2:
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Categoría</div>'
                    f'<div style="color:#ffffff;font-weight:600;margin-top:0.15rem;">{_e(tat.get("categoria"))}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Tamaño</div>'
                    f'<div style="color:#ffffff;margin-top:0.15rem;">{_e(tat.get("tamano"))}</div>',
                    unsafe_allow_html=True,
                )
            st.markdown(
                f'<div style="margin-top:0.9rem;padding-top:0.75rem;border-top:1px solid rgba(255,255,255,0.06);">'
                f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Observaciones</div>'
                f'<div style="color:#ffffff;margin-top:0.15rem;">{_e(cot.get("observaciones"))}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        # ---------- PRÓXIMA CITA ----------
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        panel_title("Próxima Cita")
        if cita_agendada:
            fecha_hora_cita = _formatear_cita(
                cita_agendada.get("fecha_cita", ""), cita_agendada.get("hora_bloque", "")
            )
            estado_cita_str = cita_agendada.get("estado_cita", "Agendada")
            with st.container(border=True):
                col_f1, col_f2 = st.columns(2)
                with col_f1:
                    st.markdown(
                        '<div style="text-align:center;display:flex;flex-direction:column;align-items:center;justify-content:center;">'
                        '<div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;">Fecha y hora</div>'
                        f'<div style="color:#ffffff;font-weight:600;margin-top:0.15rem;">{_e(fecha_hora_cita)}</div>'
                        '</div>',
                        unsafe_allow_html=True,
                    )
                with col_f2:
                    st.markdown(
                        '<div style="text-align:center;display:flex;flex-direction:column;align-items:center;justify-content:center;">'
                        '<div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;">Estado</div>'
                        f'<div style="margin-top:0.2rem;">{estado_badge(estado_cita_str)}</div>'
                        '</div>',
                        unsafe_allow_html=True,
                    )
            col_pc1, col_pc2 = st.columns(2)
            with col_pc1:
                if st.button("Reagendar Cita", key="btn_reagendar_cita", type="secondary", width="stretch"):
                    st.session_state.mostrar_reagendar = True
                    st.rerun()
                st.markdown(
                    '<div style="text-align:center;">Mueve fecha u hora · consume 1 cupo de reagendamiento por abono</div>',
                    unsafe_allow_html=True,
                )
            with col_pc2:
                if st.button("Cancelar Cita", key="btn_cancelar_cita", type="secondary", width="stretch", disabled=not citas_activas):
                    st.session_state.mostrar_cancelar_cita = True
                    st.rerun()
                st.markdown(
                    '<div style="text-align:center;">Libera el bloque horario · no cancela la cotización ni consume cupo</div>',
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                '<div style="background:#111827;border:1px solid rgba(255,255,255,0.08);border-radius:10px;padding:1.15rem 1.3rem;margin-bottom:0.5rem;color:#a1a1aa;font-size:0.875rem;">No hay cita activa para esta cotización.</div>',
                unsafe_allow_html=True,
            )

        # ---------- EXPANDER: REAGENDAR CITA ----------
        if st.session_state.get("mostrar_reagendar"):
            cita_para_reagendar = None
            for c in citas_lista:
                if c.get("estado_cita") in ("Agendada", "Reagendada"):
                    cita_para_reagendar = c
                    break

            with st.expander("Reagendar Cita", expanded=True):
                if not cita_para_reagendar:
                    alert("No hay cita activa para reagendar.", "error")
                else:
                    st.markdown(
                        f'<div style="font-weight:700;color:#ffffff;margin-bottom:0.5rem;">Reagendar Cita - Cotización {codigo}</div>'
                        f'<div style="display:flex;justify-content:space-between;margin-bottom:0.25rem;">'
                        f'<span style="color:#a1a1aa;">Fecha y hora actual:</span>'
                        f'<span style="color:#ffffff;font-weight:600;">{_e(_formatear_cita(cita_para_reagendar.get("fecha_cita", ""), cita_para_reagendar.get("hora_bloque", "")))}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                    try:
                        with get_db() as db:
                            motivos = db.execute(
                                "SELECT id_motivo, descripcion FROM public.motivos ORDER BY id_motivo"
                            ).fetchall()
                    except Exception:
                        motivos = []

                    opciones_motivo = [
                        (m.get("descripcion", ""), m.get("id_motivo"))
                        for m in motivos
                        if m.get("descripcion")
                        in ("Reprogramación por cliente", "Cliente no asistió")
                    ]

                    # Verificar cupo de reagendamientos según abonos
                    try:
                        with get_db() as db:
                            res_abonos = db.execute(
                                """
                                SELECT COUNT(*) AS total_abonos
                                FROM public.pagos
                                WHERE id_cotizacion = %s
                                  AND tipo_pago IN ('Abono', 'Nuevo Abono')
                                  AND monto >= 20000
                                """,
                                (cot.get("id_cotizacion"),),
                            ).fetchone()
                            res_reags = db.execute(
                                """
                                SELECT COUNT(*) AS total_reagendamientos
                                FROM public.citas
                                WHERE id_cotizacion = %s
                                  AND estado_cita = 'Reagendada'
                                """,
                                (cot.get("id_cotizacion"),),
                            ).fetchone()
                        abonos_validos = res_abonos["total_abonos"] if res_abonos else 0
                        reagendamientos_realizados = (
                            res_reags["total_reagendamientos"] if res_reags else 0
                        )
                    except Exception:
                        abonos_validos = 0
                        reagendamientos_realizados = 0

                    cupo_agotado = reagendamientos_realizados >= abonos_validos

                    fecha_base_reag = st.session_state.get(
                        "reagendar_fecha_ficha",
                        hoy_chile(),
                    )
                    if isinstance(fecha_base_reag, str):
                        fecha_base_reag = date.fromisoformat(fecha_base_reag[:10])
                    elif not isinstance(fecha_base_reag, date):
                        fecha_base_reag = hoy_chile()
                    if fecha_base_reag < hoy_chile():
                        fecha_base_reag = hoy_chile()

                    col_fecha_fuera, _ = st.columns(2)
                    with col_fecha_fuera:
                        nueva_fecha = st.date_input(
                            "Nueva Fecha *",
                            min_value=hoy_chile(),
                            value=fecha_base_reag,
                            key="reagendar_fecha_ficha",
                        )

                    bloques_libres = []
                    try:
                        with get_db() as db:
                            bloques_libres = citas_svc.obtener_bloques_libres(db, nueva_fecha, cot.get("id_tatuador"))
                    except Exception:
                        bloques_libres = []

                    if nueva_fecha in FERIADOS:
                        alert("Esa fecha es feriado. Elige otro día.", "warning")
                    bloques_libres = filtrar_bloques_agendables(nueva_fecha, bloques_libres, ahora_chile())
                    if not bloques_libres:
                        alert("No hay bloques disponibles ese día (hora pasada o agenda completa).", "warning")

                    if not opciones_motivo:
                        alert("No hay motivos disponibles.", "error")
                    elif cupo_agotado:
                        alert(
                            "Se requiere un nuevo abono de $20.000 para reagendar. "
                            "No hay abonos disponibles para cubrir otro reagendamiento.",
                            "error",
                        )
                    else:
                        with st.form("form_reagendar_ficha"):
                            nueva_hora = st.selectbox(
                                "Nuevo Bloque *",
                                bloques_libres,
                                key="reagendar_bloque_ficha",
                                index=None,
                                placeholder="Elige una opción",
                            )

                            motivo_desc = st.selectbox(
                                "Motivo *",
                                [o[0] for o in opciones_motivo],
                                index=None,
                                placeholder="Elige una opción",
                                key="reagendar_motivo_ficha",
                            )
                            id_motivo_sel = dict(opciones_motivo).get(motivo_desc)

                            st.markdown(
                                f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;margin-top:0.5rem;">Responsable (Tatuador)</div>', unsafe_allow_html=True
                            )
                            st.markdown(f'<div style="color:#ffffff;font-weight:600;">{responsable}</div>', unsafe_allow_html=True)

                            if st.form_submit_button("Reagendar", type="primary", width="stretch"):
                                if nueva_hora is None or motivo_desc is None:
                                    alert("Elige una opción en los campos obligatorios.", "error")
                                else:
                                    try:
                                        with get_db() as db:
                                            citas_svc.reagendar_cita(
                                                db, cita_para_reagendar["id_cita"],
                                                str(nueva_fecha), nueva_hora, user, id_motivo=id_motivo_sel
                                            )
                                        st.session_state.mostrar_reagendar = False
                                        st.rerun()
                                    except Exception as e:
                                        alert(mensaje_error(e), "error")

        # ---------- EXPANDER: CANCELAR CITA ----------
        if st.session_state.get("mostrar_cancelar_cita"):
            cita_para_cancelar = None
            for c in citas_lista:
                if c.get("estado_cita") == "Agendada":
                    cita_para_cancelar = c
                    break

            with st.expander("Cancelar Cita", expanded=True):
                if not cita_para_cancelar:
                    alert("No hay cita agendada para cancelar.", "error")
                else:
                    st.markdown(
                        f'<div style="font-weight:700;color:#ffffff;margin-bottom:0.5rem;">Cancelar Cita - Cotización {codigo}</div>'
                        f'<div style="display:flex;justify-content:space-between;margin-bottom:0.25rem;">'
                        f'<span style="color:#a1a1aa;">Fecha y hora:</span>'
                        f'<span style="color:#ffffff;font-weight:600;">{_e(_formatear_cita(cita_para_cancelar.get("fecha_cita", ""), cita_para_cancelar.get("hora_bloque", "")))}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                    try:
                        with get_db() as db:
                            motivos = db.execute(
                                "SELECT id_motivo, descripcion FROM public.motivos ORDER BY id_motivo"
                            ).fetchall()
                    except Exception:
                        motivos = []

                    opciones_motivo = [(m.get("descripcion", ""), m.get("id_motivo")) for m in motivos]

                    if not opciones_motivo:
                        alert("No hay motivos disponibles.", "error")
                    else:
                        with st.form("form_cancelar_cita_ficha"):
                            motivo_desc = st.selectbox(
                                "Motivo de cancelación *",
                                [o[0] for o in opciones_motivo],
                                index=None,
                                placeholder="Elige una opción",
                                key="cancelar_cita_motivo_ficha",
                            )
                            id_motivo_sel = dict(opciones_motivo).get(motivo_desc)

                            if st.form_submit_button("Confirmar Cancelación", type="primary", width="stretch"):
                                if motivo_desc is None:
                                    alert("Elige una opción para el motivo de cancelación.", "error")
                                else:
                                    try:
                                        with get_db() as db:
                                            citas_svc.cancelar_cita(
                                                db, cita_para_cancelar["id_cita"], id_motivo_sel, user
                                            )
                                        st.session_state.mostrar_cancelar_cita = False
                                        st.rerun()
                                    except Exception as e:
                                        alert(mensaje_error(e), "error")

        # ---------- HISTORIAL ----------
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        panel_title("Historial")
        segs = detalle.get("seguimientos", []) or []
        reag = [c for c in citas_lista if c.get("estado_cita") == "Reagendada"]
        with st.container(border=True):
            col_h1, col_h2, col_h3, col_h4 = st.columns(4)
            with col_h1:
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Pagos</div>'
                    f'<div style="color:#ffffff;font-weight:600;font-size:1rem;margin-top:0.15rem;">{len(pagos_lista)}</div>',
                    unsafe_allow_html=True,
                )
            with col_h2:
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Citas</div>'
                    f'<div style="color:#ffffff;font-weight:600;font-size:1rem;margin-top:0.15rem;">{len(citas_lista)}</div>',
                    unsafe_allow_html=True,
                )
            with col_h3:
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Seguimientos</div>'
                    f'<div style="color:#ffffff;font-weight:600;font-size:1rem;margin-top:0.15rem;">{len(segs)}</div>',
                    unsafe_allow_html=True,
                )
            with col_h4:
                st.markdown(
                    '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Reagendamientos</div>'
                    f'<div style="color:#ffffff;font-weight:600;font-size:1rem;margin-top:0.15rem;">{len(reag)}</div>',
                    unsafe_allow_html=True,
                )

        # ---------- DETALLE DE CITAS ----------
        if citas_lista:
            st.markdown(
                '<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;margin-top:1rem;margin-bottom:0.5rem;">Citas de esta cotización</div>',
                unsafe_allow_html=True,
            )
            for cit in citas_lista:
                _fh = _formatear_cita(cit.get("fecha_cita", ""), cit.get("hora_bloque", ""))
                _ec = cit.get("estado_cita", "—") or "—"
                st.markdown(
                    '<div style="background:#111827;border:1px solid rgba(255,255,255,0.08);border-radius:10px;padding:0.75rem 1rem;margin-bottom:0.5rem;">'
                    '<div style="display:flex;gap:1rem;align-items:center;">'
                    f'<div style="flex:1;color:#ffffff;font-size:0.85rem;">{_e(_fh)}</div>'
                    f'<div style="flex:1;">{estado_badge(_ec)}</div>'
                    '</div>'
                    '</div>',
                    unsafe_allow_html=True,
                )

