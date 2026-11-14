import streamlit as st
from types import SimpleNamespace
from utils.db import get_db
from utils.session import is_dueno, is_tatuador
from components.kpi_cards import panel_title, alert, pagina_header, kpi_card, estado_badge
from theme import load_theme
from app.services import citas as citas_svc
from app.services import clientes as clientes_svc
from app.services import tatuajes as tatuajes_svc
from app.services import cotizaciones as cotizaciones_svc
from app.services import pagos as pagos_svc
from utils.formato import clp
from datetime import date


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

    # ============================================================
    # ESTADO 1: LISTADO DE COTIZACIONES
    # ============================================================
    if st.session_state.cotizacion_estado == "listado":
        col_top1, col_top2 = st.columns([3, 1], vertical_alignment="center")
        with col_top1:
            pagina_header("Cotizaciones",
                        "Listado y administración de cotizaciones del estudio.")
        with col_top2:
            if st.button("+ Nueva Cotización", type="primary", width="stretch"):
                st.session_state.cotizacion_estado = "crear"
                st.session_state.cotizacion_paso = 1
                st.rerun()

        try:
            with get_db() as db:
                cots = cotizaciones_svc.obtener_cotizaciones(db, user) or []
        except Exception as e:
            alert(str(e), "error")
            cots = []

        if cots:
            from components.tables import render_tabla_estilizada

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
                st.info("No hay cotizaciones que coincidan con el filtro.")
            else:
                # Encabezado visual de la tabla con columna Acción
                cols_header = st.columns([1, 2, 1, 1, 1.5])
                cols_header[0].markdown("**Código**")
                cols_header[1].markdown("**Cliente**")
                cols_header[2].markdown("**Estado**")
                cols_header[3].markdown("**Monto**")
                cols_header[4].markdown("**Acción**")

                for c in cots_filtradas:
                    codigo = str(c.get("id_cotizacion", ""))[:8]
                    cliente = f"{c.get('cliente_nombre', '')} {c.get('cliente_apellido', '')}".strip(
                    ) or "Sin cliente"
                    estado = c.get("estado_caja") or "—"
                    monto = c.get("monto_cotizado", 0)

                    cols = st.columns([1, 2, 1, 1, 1.5])
                    cols[0].markdown(f"C-{codigo}")
                    cols[1].markdown(cliente)
                    cols[2].markdown(estado_badge(estado),
                                    unsafe_allow_html=True)
                    cols[3].markdown(f"${monto:,.0f}")
                    with cols[4]:
                        if st.button("Abrir →", key=f"abrir_tabla_{codigo}", width='stretch'):
                            st.session_state.id_cotizacion_abierta = str(
                                c.get("id_cotizacion"))
                            st.session_state.cotizacion_estado = "ficha"
                            st.rerun()

                st.caption(
                    f"{len(cots_filtradas)} cotización(es) encontrada(s)")
        else:
            st.info("No hay cotizaciones registradas.")

    # ============================================================
    # ESTADO 2: FORMULARIO DE CREACIÓN (3 pasos) - Layout 70/30
    # ============================================================
    elif st.session_state.cotizacion_estado == "crear":
        pagina_header("Nueva Cotización", "Crea un cliente, diseña el tatuaje y genera la cotización en tres pasos.")
 
        paso = st.session_state.cotizacion_paso
 
        col_izquierda, col_derecha = st.columns([7, 3])
 
        # ---------- COLUMNA DERECHA: Card fija ----------
        with col_derecha:
            st.markdown(
                """
                <div class="cot-sidebar-card">
                    <div class="cot-sidebar-title">Sin apuro por la fecha</div>
                    <div class="cot-sidebar-item">
                        <span class="cot-sidebar-label">Estado</span>
                        <span class="cot-sidebar-value">Solo cotizando</span>
                    </div>
                    <div class="cot-sidebar-item">
                        <span class="cot-sidebar-label">Fecha</span>
                        <span class="cot-sidebar-value">No requerida</span>
                    </div>
                    <div class="cot-sidebar-item">
                        <span class="cot-sidebar-label">Pago</span>
                        <span class="cot-sidebar-value">No requerido</span>
                    </div>
                    <div class="cot-sidebar-text">
                        Después de guardar podrás registrar un abono y elegir un bloque libre.<br>
                        La confirmación requiere un abono mínimo de $20.000.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        # ---------- COLUMNA IZQUIERDA: Formulario ----------
        with col_izquierda:
            # ----- PASO 1: CLIENTE -----
            if paso == 1:
                st.markdown('<div class="cot-card">', unsafe_allow_html=True)
                st.markdown('<div class="cot-card-title">01 Cliente</div>', unsafe_allow_html=True)
                st.markdown('<div class="cot-card-subtitle">Nombre, apellido, teléfono y correo son obligatorios.</div>', unsafe_allow_html=True)
 
                busca_cliente = st.text_input(
                    "Buscar cliente existente (nombre, apellido o teléfono)",
                    key="wizard_busca_cliente",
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
                            if st.button("Seleccionar", key=f"sel_cliente_{sug.get('id_cliente')}", width="stretch", type="secondary"):
                                st.session_state.id_cliente = sug["id_cliente"]
                                st.session_state.cliente_nombre = nombre_sug
                                st.session_state.wizard_cli_nombre = sug.get("nombre", "")
                                st.session_state.wizard_cli_apellido = sug.get("apellido", "")
                                st.session_state.wizard_cli_telefono = sug.get("telefono", "")
                                st.session_state.wizard_cli_correo = sug.get("correo", "")
                                st.session_state.wizard_cli_instagram = sug.get("instagram", "")
                                st.session_state.wizard_cli_sexo = sug.get("sexo", "")
                                st.session_state.wizard_cli_edad = sug.get("edad")
                                st.session_state.wizard_cli_ciudad = sug.get("ciudad", "")
                                st.session_state.wizard_cli_medio = sug.get("medio_contacto", "")
                                st.session_state.cotizacion_paso = 2
                                st.rerun()
 
                st.markdown('<div style="margin-bottom:1rem;"></div>', unsafe_allow_html=True)
 
                with st.form("form_cliente_wizard"):
                    col_nom, col_ape = st.columns(2)
                    with col_nom:
                        nombre = st.text_input("Nombre *", max_chars=50, key="wizard_cli_nombre")
                    with col_ape:
                        apellido = st.text_input("Apellido *", max_chars=50, key="wizard_cli_apellido")
 
                    col_tel, col_correo = st.columns(2)
                    with col_tel:
                        telefono = st.text_input("Teléfono/WhatsApp *", placeholder="+56912345678", key="wizard_cli_telefono")
                    with col_correo:
                        correo = st.text_input("Correo electrónico *", placeholder="usuario@dominio.cl", key="wizard_cli_correo")
 
                    medio = st.selectbox("Medio de contacto (opcional)", ["", "Instagram", "WhatsApp", "Recomendación"], key="wizard_cli_medio")
 
                    col_insta, col_sexo, col_edad, col_ciudad = st.columns(4)
                    with col_insta:
                        instagram = st.text_input("Instagram (opcional)", placeholder="@usuario", key="wizard_cli_instagram")
                    with col_sexo:
                        sexo = st.selectbox("Sexo (opcional)", ["", "Mujer", "Hombre", "No Especifica"], key="wizard_cli_sexo")
                    with col_edad:
                        edad = st.number_input("Edad (opcional)", min_value=14, max_value=100, value=None, key="wizard_cli_edad")
                    with col_ciudad:
                        ciudad = st.selectbox("Ciudad (opcional)", ["", "Coquimbo", "La Serena", "Santiago", "Otra Ciudad"], key="wizard_cli_ciudad")
 
                    col_btn1, col_btn2 = st.columns(2)
                    with col_btn1:
                        submitted = st.form_submit_button("Guardar Cliente y Siguiente", type="primary", width="stretch")
                    with col_btn2:
                        cancelar = st.form_submit_button("Cancelar", type="secondary", width="stretch")
 
                    if submitted:
                        if not nombre or not apellido or not telefono or not correo:
                            alert("Nombre, apellido, teléfono y correo son obligatorios.", "error")
                        else:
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
                                st.session_state.id_cliente = cliente_encontrado["id_cliente"]
                                st.session_state.cliente_nombre = f"{cliente_encontrado.get('nombre', '')} {cliente_encontrado.get('apellido', '')}"
                                st.session_state.cotizacion_paso = 2
                                st.info(f"Cliente ya existente: {st.session_state.cliente_nombre}. Continuando con el tatuaje...")
                                st.rerun()
                            else:
                                try:
                                    datos = SimpleNamespace(
                                        nombre=nombre, apellido=apellido, telefono=telefono,
                                        correo=correo, instagram=instagram or None,
                                        sexo=sexo or None, edad=edad,
                                        ciudad=ciudad or None, medio_contacto=medio or None,
                                    )
                                    with get_db() as db:
                                        res = clientes_svc.crear_cliente(db, datos, id_usuario)
                                    st.session_state.id_cliente = res["id_cliente"]
                                    st.session_state.cliente_nombre = f"{nombre} {apellido}"
                                    st.session_state.cotizacion_paso = 2
                                    st.success("Cliente guardado correctamente. Continuando con el tatuaje...")
                                    st.rerun()
                                except Exception as e:
                                    alert(str(e), "error")
 
                    if cancelar:
                        st.session_state.cotizacion_estado = "listado"
                        st.rerun()
 
                st.markdown('</div>', unsafe_allow_html=True)
 
            # ----- PASO 2: DISEÑO Y PRESUPUESTO -----
            elif paso == 2:
                st.markdown('<div class="cot-card">', unsafe_allow_html=True)
                st.markdown('<div class="cot-card-title">02 Diseño y presupuesto</div>', unsafe_allow_html=True)
                st.markdown('<div class="cot-card-subtitle">Estilo, zona del cuerpo y tamaño son obligatorios.</div>', unsafe_allow_html=True)
 
                st.markdown(
                    f'<div style="color:#c9d1d9;font-size:0.875rem;margin-bottom:1rem;">Cliente: <b style="color:#ffffff;">{st.session_state.get("cliente_nombre", "")}</b></div>',
                    unsafe_allow_html=True,
                )
 
                with st.form("form_tat"):
                    col_est, col_zon = st.columns(2)
                    with col_est:
                        estilo = st.selectbox("Estilo *", ["Anime", "Tradicional", "Fineline", "Blackwork", "Realismo"], key="wizard_tat_estilo")
                    with col_zon:
                        zona = st.selectbox("Zona del cuerpo *", ["Brazo", "Antebrazo", "Pierna", "Espalda", "Pecho", "Costillas"], key="wizard_tat_zona")
 
                    col_tam, col_mon = st.columns(2)
                    with col_tam:
                        tamano = st.selectbox("Tamaño *", ["Pequeño (<5cm)", "Mediano (5-15cm)", "Grande (>15cm)"], key="wizard_tat_tamano")
                    with col_mon:
                        monto = st.number_input("Monto Cotizado (CLP) *", min_value=20000, step=5000, key="wizard_cot_monto")
                        st.markdown(f'<div style="color:#8b949e;font-size:0.7rem;">→ {clp(monto)}</div>', unsafe_allow_html=True)
 
                    responsable = st.text_input("Responsable (Tatuador) *", value=st.session_state.get("user", {}).get("nombre", ""), key="wizard_tat_resp")
 
                    col_btn1, col_btn2, col_btn3 = st.columns(3)
                    with col_btn1:
                        submitted = st.form_submit_button("Guardar Tatuaje y Siguiente", type="primary", width="stretch")
                    with col_btn2:
                        atras = st.form_submit_button("Volver al Cliente", type="secondary", width="stretch")
                    with col_btn3:
                        cancelar = st.form_submit_button("Cancelar", type="secondary", width="stretch")
 
                    if submitted:
                        try:
                            datos = SimpleNamespace(
                                estilo=estilo, categoria=None,
                                zona_cuerpo=zona, tamano=tamano,
                            )
                            with get_db() as db:
                                res = tatuajes_svc.crear_tatuaje(db, datos)
                            st.session_state.id_tatuaje = res["id_tatuaje"]
                            st.session_state.cotizacion_paso = 3
                            st.session_state.wizard_cot_monto_valor = monto
                            st.session_state.wizard_cot_responsable = responsable
                            st.success("Tatuaje guardado correctamente. Continuando con la cotización...")
                            st.rerun()
                        except Exception as e:
                            alert(str(e), "error")
 
                    if atras:
                        st.session_state.cotizacion_paso = 1
                        st.rerun()
 
                    if cancelar:
                        st.session_state.cotizacion_estado = "listado"
                        st.rerun()
 
                st.markdown('</div>', unsafe_allow_html=True)
 
            # ----- PASO 3: INFORMACIÓN OPCIONAL -----
            elif paso == 3:
                st.markdown('<div class="cot-card">', unsafe_allow_html=True)
                st.markdown('<div class="cot-card-title">03 Información opcional</div>', unsafe_allow_html=True)
 
                nombre_cli = st.session_state.get("cliente_nombre", "")
                nombre_tat = st.session_state.get("wizard_cot_responsable") or st.session_state.get("user", {}).get("nombre", "")
 
                st.markdown(
                    f"""
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.75rem;">
                        <div style="color:#ffffff;font-weight:700;">Información Cotización</div>
                    </div>
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <div style="color:#a1a1aa;font-size:0.7rem;">Cliente</div>
                        <div style="color:#ffffff;font-weight:600;">{nombre_cli}</div>
                    </div>
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-top:0.25rem;">
                        <div style="color:#a1a1aa;font-size:0.7rem;">Responsable</div>
                        <div style="color:#ffffff;font-weight:600;">{nombre_tat}</div>
                    </div>
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-top:0.25rem;">
                        <div style="color:#a1a1aa;font-size:0.7rem;">Monto cotizado</div>
                        <div style="color:#ffffff;font-weight:600;">{clp(st.session_state.get('wizard_cot_monto_valor', 0))}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
 
                col_insta, col_cat = st.columns(2)
                with col_insta:
                    instagram_opt = st.text_input("Instagram (opcional)", placeholder="@usuario", key="wizard_opt_instagram")
                with col_cat:
                    categoria_opt = st.text_input("Categoría (opcional)", key="wizard_opt_categoria")
 
                col_sexo, col_edad, col_ciudad = st.columns(3)
                with col_sexo:
                    sexo_opt = st.selectbox("Sexo (opcional)", ["", "Mujer", "Hombre", "No Especifica"], key="wizard_opt_sexo")
                with col_edad:
                    edad_opt = st.number_input("Edad (opcional)", min_value=14, max_value=100, value=None, key="wizard_opt_edad")
                with col_ciudad:
                    ciudad_opt = st.selectbox("Ciudad (opcional)", ["", "Coquimbo", "La Serena", "Santiago", "Otra Ciudad"], key="wizard_opt_ciudad")
 
                observaciones = st.text_area("Observaciones (opcional)", key="wizard_opt_obs")
                encuesta = st.number_input("Resultado Encuesta 1-5 (opcional)", min_value=1, max_value=5, value=None, key="wizard_opt_enc")
 
                total_pagado = 0
                if total_pagado == 0:
                    estado_caja = "Solo cotizando"
                elif total_pagado < 20000:
                    estado_caja = "Abono pendiente"
                else:
                    estado_caja = "Abonado/confirmado"
 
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
                    id_cliente = st.session_state.get("id_cliente", "")
                    id_tatuaje = st.session_state.get("id_tatuaje", "")
                    id_tatuador = st.session_state.get("user", {}).get("id_usuario", "")
 
                    if not id_cliente or not id_tatuaje or not id_tatuador:
                        alert("Faltan datos del cliente, tatuaje o tatuador. Vuelve al inicio del formulario.", "error")
                    else:
                        try:
                            # --- DEBUG: Antes de crear ---
                            st.error(f"DEBUG ANTES: cotizacion_estado={st.session_state.cotizacion_estado}")
 
                            datos = SimpleNamespace(
                                id_cliente=id_cliente, id_tatuaje=id_tatuaje, id_tatuador=id_tatuador,
                                monto_cotizado=st.session_state.get("wizard_cot_monto_valor", 0), estado_caja=estado_caja,
                                observaciones=observaciones or None, resultado_encuesta=encuesta,
                            )
                            with get_db() as db:
                                res = cotizaciones_svc.crear_cotizacion(db, datos)
                            st.success(f"ID generado: {res['id_cotizacion']}")
 
                            # --- DEBUG: Después de crear ---
                            st.error(f"DEBUG DESPUES: res={res}")
                            st.error(f"DEBUG DESPUES: res['id_cotizacion']={res.get('id_cotizacion') if res else None}")
 
                            st.session_state.id_cotizacion_abierta = str(res["id_cotizacion"])
                            st.session_state.cotizacion_estado = "ficha"
 
                            # --- DEBUG: Antes de rerun ---
                            st.error(f"DEBUG ANTES RERUN: id_cotizacion_abierta={st.session_state.id_cotizacion_abierta}")
                            st.error(f"DEBUG ANTES RERUN: cotizacion_estado={st.session_state.cotizacion_estado}")
                            st.error("DEBUG: VOY A FICHA")
 
                            st.rerun()
                        except Exception as e:
                            alert(str(e), "error")
 
                st.markdown('</div>', unsafe_allow_html=True)
 
    # ============================================================
    # ESTADO 3: FICHA OPERATIVA (misma pantalla, sin navegar)
    # ============================================================
    elif st.session_state.cotizacion_estado == "ficha" and st.session_state.id_cotizacion_abierta:
        id_cotizacion = st.session_state.id_cotizacion_abierta
 
        try:
            detalle = cotizaciones_svc.obtener_detalle_cotizacion(id_cotizacion)
        except Exception as e:
            alert(str(e), "error")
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
        fecha_str = str(fecha_creado)[:16] if fecha_creado else "—"
        responsable = tatdor.get("nombre") or "—"
        codigo = str(id_cotizacion)[:8]
 
        # ¿Hay cita agendada?
        cita_agendada = None
        for c in citas_lista:
            if c.get("estado_cita") == "Agendada":
                cita_agendada = c
                break

        # Estado comercial calculado según pagos y cita (Reglas de negocio)
        if total_pagado == 0:
            estado_efectivo = "Solo cotizando"
        elif total_pagado < 20000:
            estado_efectivo = "Abono pendiente"
        elif total_pagado >= 20000 and not cita_agendada:
            estado_efectivo = "Abono pendiente"
        else:
            estado_efectivo = "Abonado/confirmado"
 
        pagina_header(
            f"Cotización {codigo}",
            f"Cliente: {nombre_cliente}  ·  Registrada: {fecha_str}",
        )
 
        # ---------- CABECERA ----------
        st.markdown(
            f"""
            <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:1rem;">
                <div>
                    <div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;letter-spacing:0.05em;">Cliente</div>
                    <div style="font-size:1.25rem;font-weight:700;color:#ffffff;">{nombre_cliente}</div>
                </div>
                <div style="text-align:right;">
                    <div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;">Código</div>
                    <div style="font-size:1rem;font-weight:600;color:#ffffff;">C-{codigo}</div>
                    <div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;margin-top:0.25rem;">Registrada</div>
                    <div style="font-size:0.875rem;color:#ffffff;">{fecha_str}</div>
                </div>
            </div>
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:1rem;">
                <div>
                    <div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;">Estado comercial</div>
                    {estado_badge(estado_efectivo)}
                </div>
                <div>
                    <div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;">Responsable</div>
                    <div style="font-size:0.875rem;color:#ffffff;font-weight:600;">{responsable}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
 
        # ---------- KPIs ----------
        k1, k2, k3 = st.columns(3)
        with k1:
            kpi_card("Monto cotizado", clp(monto_cotizado))
        with k2:
            kpi_card("Pagos recibidos", clp(total_pagado))
        with k3:
            kpi_card("Saldo pendiente", clp(saldo_pendiente))
 
        # ---------- MENSAJE DE ESTADO ----------
        if total_pagado >= 20000 and not cita_agendada:
            st.success("✅ Ya puedes reservar un bloque.")
 
        # ---------- BOTONES ----------
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        acc1, acc2, acc3, acc4 = st.columns(4)
        with acc1:
            if st.button("Registrar Abono", key="btn_registrar_abono", type="primary", width="stretch"):
                st.session_state.mostrar_abono = True
                st.rerun()
        with acc2:
            puede_reservar = total_pagado >= 20000 and not cita_agendada
            if st.button(
                "Agendar Cita",
                key="btn_agendar_cita",
                type="secondary",
                width="stretch",
                disabled=not puede_reservar,
            ):
                st.session_state.mostrar_agendar = True
                st.rerun()
        with acc3:
            if st.button("Editar Cotización", key="btn_editar_cotizacion", type="secondary", width="stretch"):
                st.session_state.cotizacion_paso = 3
                st.rerun()
        with acc4:
            if st.button("Volver al listado", key="btn_volver_listado", type="secondary", width="stretch"):
                st.session_state.cotizacion_estado = "listado"
                st.session_state.id_cotizacion_abierta = None
                st.session_state.cotizacion_paso = 1
                st.rerun()
 
        # ---------- CLIENTE ----------
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        panel_title("Cliente")
        cl1, cl2 = st.columns(2)
        with cl1:
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Nombre</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;font-weight:600;margin-bottom:0.75rem;">{cli.get("nombre") or "—"}</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Teléfono</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;margin-bottom:0.75rem;">{cli.get("telefono") or "—"}</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Instagram</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;margin-bottom:0;">{cli.get("instagram") or "—"}</div>', unsafe_allow_html=True)
        with cl2:
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Apellido</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;font-weight:600;margin-bottom:0.75rem;">{cli.get("apellido") or "—"}</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Correo</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;margin-bottom:0.75rem;">{cli.get("correo") or "—"}</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Ciudad</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;margin-bottom:0;">{cli.get("ciudad") or "—"}</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Medio contacto</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;margin-bottom:0;">{cli.get("medio_contacto") or "—"}</div>', unsafe_allow_html=True)
 
        # ---------- DISEÑO ----------
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        panel_title("Diseño")
        d1, d2 = st.columns(2)
        with d1:
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Estilo</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;font-weight:600;margin-bottom:0.75rem;">{tat.get("estilo") or "—"}</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Zona cuerpo</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;margin-bottom:0;">{tat.get("zona_cuerpo") or "—"}</div>', unsafe_allow_html=True)
        with d2:
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Categoría</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;font-weight:600;margin-bottom:0.75rem;">{tat.get("categoria") or "—"}</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Tamaño</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;margin-bottom:0;">{tat.get("tamano") or "—"}</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;margin-top:0.5rem;">Observaciones</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="color:#ffffff;">{cot.get("observaciones") or "—"}</div>', unsafe_allow_html=True)
 
        # ---------- PRÓXIMA CITA ----------
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        panel_title("Próxima Cita")
        if cita_agendada:
            fecha_cita_str = str(cita_agendada.get("fecha_cita", ""))[:10]
            hora_cita = cita_agendada.get("hora_bloque", "—")
            st.markdown(
                f"""
                <div style="background:#111827;border:1px solid rgba(255,255,255,0.08);border-radius:10px;padding:1.5rem;margin-bottom:1rem;">
                    <div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;">Fecha</div>
                    <div style="color:#ffffff;font-weight:600;">{fecha_cita_str}</div>
                    <div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;margin-top:0.5rem;">Hora</div>
                    <div style="color:#ffffff;font-weight:600;">{hora_cita}</div>
                    <div style="font-size:0.75rem;color:#8b949e;text-transform:uppercase;margin-top:0.5rem;">Estado</div>
                    <div style="color:#00d084;font-weight:600;">Agendada</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.info("No hay cita agendada para esta cotización.")
 
        # ---------- HISTORIAL ----------
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        panel_title("Historial")
        h1, h2, h3, h4 = st.columns(4)
        with h1:
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Pagos</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;font-weight:600;">{len(pagos_lista)}</div>', unsafe_allow_html=True)
        with h2:
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Citas</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;font-weight:600;">{len(citas_lista)}</div>', unsafe_allow_html=True)
        with h3:
            segs = detalle.get("seguimientos", []) or []
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Seguimientos</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;font-weight:600;">{len(segs)}</div>', unsafe_allow_html=True)
        with h4:
            reag = [c for c in citas_lista if c.get("estado_cita") == "Reagendada"]
            st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Reagendamientos</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="color:#ffffff;font-weight:600;">{len(reag)}</div>', unsafe_allow_html=True)
 
        # ---------- EXPANDER: REGISTRAR ABONO ----------
        if st.session_state.get("mostrar_abono"):
            with st.expander("Registrar Abono", expanded=True):
                st.markdown(
                    f"""
                    <div style="background:#111827;border:1px solid rgba(255,255,255,0.08);border-radius:10px;padding:1.5rem;margin-bottom:1.5rem;">
                        <div style="font-weight:700;color:#ffffff;margin-bottom:0.5rem;">Cotización {codigo}</div>
                        <div style="display:flex;justify-content:space-between;margin-bottom:0.25rem;">
                            <span style="color:#a1a1aa;">Cliente:</span>
                            <span style="color:#ffffff;font-weight:600;">{nombre_cliente}</span>
                        </div>
                        <div style="display:flex;justify-content:space-between;margin-bottom:0.25rem;">
                            <span style="color:#a1a1aa;">Monto cotizado:</span>
                            <span style="color:#ffffff;font-weight:600;">{clp(monto_cotizado)}</span>
                        </div>
                        <div style="display:flex;justify-content:space-between;margin-bottom:0.25rem;">
                            <span style="color:#a1a1aa;">Pagos recibidos:</span>
                            <span style="color:#00d084;font-weight:600;">{clp(total_pagado)}</span>
                        </div>
                        <div style="display:flex;justify-content:space-between;margin-bottom:0;">
                            <span style="color:#a1a1aa;">Saldo pendiente:</span>
                            <span style="color:#e50914;font-weight:600;">{clp(saldo_pendiente)}</span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
 
                with st.form("form_abono_ficha"):
                    col_monto, col_tipo = st.columns(2)
                    with col_monto:
                        monto_pago = st.number_input("Monto (CLP)", min_value=20000, step=5000, key="abono_monto_ficha")
                    with col_tipo:
                        tipo_pago = st.selectbox("Tipo de Pago", ["Abono", "Saldo", "Nuevo Abono"], key="abono_tipo_ficha")
 
                    if st.form_submit_button("Registrar Abono", type="primary", width="stretch"):
                        if monto_pago < 20000:
                            alert("El abono mínimo es $20.000", "error")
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
                                alert(str(e), "error")
 
        # ---------- EXPANDER: AGENDAR CITA ----------
        if st.session_state.get("mostrar_agendar"):
            puede_reservar_bloque = total_pagado >= 20000
 
            with st.expander("Agendar Cita", expanded=True):
                st.markdown(
                    f"""
                    <div style="background:#111827;border:1px solid rgba(255,255,255,0.08);border-radius:10px;padding:1.5rem;margin-bottom:1.5rem;">
                        <div style="font-weight:700;color:#ffffff;margin-bottom:0.5rem;">Agendar Cita - Cotización {codigo}</div>
                        <div style="display:flex;justify-content:space-between;margin-bottom:0.25rem;">
                            <span style="color:#a1a1aa;">Cliente:</span>
                            <span style="color:#ffffff;font-weight:600;">{nombre_cliente}</span>
                        </div>
                        <div style="display:flex;justify-content:space-between;margin-bottom:0.25rem;">
                            <span style="color:#a1a1aa;">Saldo pendiente:</span>
                            <span style="color:#ffffff;font-weight:600;">{clp(saldo_pendiente)}</span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
 
                if not puede_reservar_bloque:
                    alert("Se requiere al menos $20.000 en pagos para agendar una cita.", "error")
                elif cita_agendada:
                    alert("Esta cotización ya tiene una cita agendada.", "error")
                else:
                    with st.form("form_agendar_ficha"):
                        col_fecha, col_bloque = st.columns(2)
                        with col_fecha:
                            fecha_cita = st.date_input("Fecha *", min_value=date.today(), key="agendar_fecha_ficha")
                        with col_bloque:
                            hora_bloque = st.selectbox("Bloque *", ["10:00", "13:00", "16:00", "18:00"], key="agendar_bloque_ficha")
 
                        id_tatuador = cot.get("id_tatuador")
                        st.markdown(
                            f'<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;margin-top:0.5rem;">Responsable (Tatuador)</div>', unsafe_allow_html=True
                        )
                        st.markdown(f'<div style="color:#ffffff;font-weight:600;">{responsable}</div>', unsafe_allow_html=True)
 
                        if st.form_submit_button("Agendar Cita", type="primary", width="stretch"):
                            try:
                                datos = SimpleNamespace(
                                    id_cotizacion=id_cotizacion,
                                    fecha_cita=str(fecha_cita),
                                    hora_bloque=hora_bloque,
                                    id_tatuador=id_tatuador,
                                    id_motivo=1,
                                    estado_cita="Agendada",
                                )
                                with get_db() as db:
                                    citas_svc.crear_cita(db, datos, user)
                                st.session_state.mostrar_agendar = False
                                st.rerun()
                            except Exception as e:
                                alert(str(e), "error")
 