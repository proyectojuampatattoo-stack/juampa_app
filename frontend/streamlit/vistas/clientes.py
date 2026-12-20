from datetime import date

import streamlit as st

from types import SimpleNamespace

from utils.db import get_db

from components.kpi_cards import panel_title, alert, pagina_header, kpi_card, estado_badge, estado_campo, tarjeta_crm

from theme import load_theme

from app.services import clientes as clientes_svc

from app.services import cotizaciones as cotizaciones_svc

from app.services import citas as citas_svc

from utils.formato import a_hora_chile, clp, hoy_chile, telefono_valido, correo_valido

from app.core.catalogos import SEXOS, CIUDADES, CIUDADES, CIUDADES, MEDIOS_CONTACTO

from utils.session import is_tatuador

from app.validators.edad import calcular_edad, validar_mayoria_edad
from app.validators.clientes import normalizar_telefono
from utils.errores import mensaje_error





def render():

    load_theme()



    user = st.session_state.get("user")

    if not user:

        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")

        return



    id_usuario = user.get("id_usuario")

    aviso_cliente = st.session_state.pop("cliente_aviso", None)
    if aviso_cliente:
        alert(aviso_cliente["mensaje"], aviso_cliente["tipo"])



    # ============================================================

    # ESTADO DE SESIÓN PARA LISTADO Y PAGINACIÓN

    # ============================================================

    if "clientes_page" not in st.session_state:

        st.session_state.clientes_page = 1

    PAGE_SIZE = 10



    # ============================================================

    # CARGA DE DATOS (lógica sin cambios)

    # ============================================================

    try:

        with get_db() as db:

            clientes_todos = clientes_svc.obtener_clientes(db, user) or []

            todas_cotizaciones = cotizaciones_svc.obtener_cotizaciones(db, user) or []

            todas_citas = citas_svc.obtener_citas(db, user) or []

    except Exception as e:

        alert(f"Error al cargar datos: {str(e)}", "error")

        clientes_todos = []

        todas_cotizaciones = []

        todas_citas = []



    # ============================================================

    # FICHA 360° DEL CLIENTE (cuando se selecciona uno)

    # ============================================================

    cliente_ficha_id = st.session_state.get("cliente_ficha_id")

    if cliente_ficha_id:

        cliente_sel = None

        for c in clientes_todos:

            if c.get("id_cliente") == cliente_ficha_id:

                cliente_sel = c

                break



        if not cliente_sel:

            alert("Cliente no encontrado.", "error")

            st.session_state.cliente_ficha_id = None

            st.rerun()



        nombre_cliente = f"{cliente_sel.get('nombre', '')} {cliente_sel.get('apellido', '')}".strip() or "Sin nombre"

        pagina_header(

            f"Ficha: {nombre_cliente}",

            "Historial completo de la relación con el estudio",

        )



        # Mensaje informativo
        st.caption(
            "Editar el contacto no cambia la historia. "
            "Los pagos, cotizaciones y citas anteriores conservan sus registros. "
            "Los cambios se aplican a futuras cotizaciones y citas."
        )



        # ============================================================

        # 1. DATOS DE CONTACTO EDITABLES

        # ============================================================

        panel_title("Datos de contacto")

        with st.form("form_editar_cliente_ficha"):

            col1, col2 = st.columns(2)

            with col1:

                f_nombre = st.text_input("Nombre", value=cliente_sel.get("nombre", "") or "", max_chars=50)

                f_telefono = st.text_input("Teléfono/WhatsApp", value=cliente_sel.get("telefono", "") or "", placeholder="+56912345678")

                if f_telefono:

                    if telefono_valido(f_telefono):

                        estado_campo("Formato válido: 8 a 15 dígitos, con + opcional.", True)

                    else:

                        estado_campo("Teléfono inválido. Usa solo números y un + inicial opcional.", False)

                f_instagram = st.text_input("Instagram", value=cliente_sel.get("instagram", "") or "", placeholder="@usuario")

                f_nacimiento = st.date_input(
                    "Fecha de nacimiento",
                    value=cliente_sel.get("fecha_nacimiento") or None,
                    min_value=date(1900, 1, 1),
                    max_value=hoy_chile(),
                    key="ficha_nacimiento",
                )
                f_autorizacion = st.checkbox(
                    "El cliente es menor de 18 años y cuento con la autorización del tutor",
                    value=bool(cliente_sel.get("autorizacion_tutor")),
                    key="ficha_autorizacion",
                )
                if f_nacimiento:
                    try:
                        edad_actual = calcular_edad(f_nacimiento, hoy=hoy_chile())
                        st.caption(f"Edad: {edad_actual} años")
                    except ValueError:
                        edad_actual = cliente_sel.get("edad")
                else:
                    edad_actual = cliente_sel.get("edad")
                    if edad_actual is not None:
                        st.caption(f"Edad: {edad_actual} años")

                opciones_medio = ["Instagram", "WhatsApp", "Recomendación"]

                medio_actual = cliente_sel.get("medio_contacto")

                f_medio = st.selectbox(

                    "Medio de contacto",

                    opciones_medio,

                    index=opciones_medio.index(medio_actual)

                    if medio_actual in opciones_medio

                    else None,

                    placeholder="Elige una opción",

                    key="ficha_medio",

                )

            with col2:

                f_apellido = st.text_input("Apellido", value=cliente_sel.get("apellido", "") or "", max_chars=50)

                f_correo = st.text_input("Correo electrónico", value=cliente_sel.get("correo", "") or "", placeholder="usuario@dominio.cl")

                if f_correo:

                    if correo_valido(f_correo):

                        estado_campo("Formato de correo válido.", True)

                    else:

                        estado_campo("Correo inválido. Ejemplo: usuario@dominio.cl", False)

                opciones_sexo = list(SEXOS)

                sexo_actual = cliente_sel.get("sexo")

                f_sexo = st.selectbox(

                    "Sexo",

                    opciones_sexo,

                    index=opciones_sexo.index(sexo_actual)

                    if sexo_actual in opciones_sexo

                    else None,

                    placeholder="Elige una opción",

                    key="ficha_sexo",

                )

                opciones_ciudad = list(CIUDADES)

                ciudad_actual = cliente_sel.get("ciudad")

                f_ciudad = st.selectbox(

                    "Ciudad",

                    opciones_ciudad,

                    index=opciones_ciudad.index(ciudad_actual)

                    if ciudad_actual in opciones_ciudad

                    else None,

                    placeholder="Elige una opción",

                    key="ficha_ciudad",

                )



            col_btn_save, col_btn_cancel = st.columns(2)

            with col_btn_save:

                guardar_ficha = st.form_submit_button("Guardar cambios", type="primary", width='stretch')

            with col_btn_cancel:

                cancelar_ficha = st.form_submit_button("Cancelar", type="secondary", width='stretch')


            if guardar_ficha:

                if not f_telefono or not telefono_valido(f_telefono):

                    alert("Teléfono inválido. Usa solo números, con un + inicial opcional y 8 a 15 dígitos.", "error")

                elif not f_correo or not correo_valido(f_correo):

                    alert("Correo inválido. Ejemplo: usuario@dominio.cl", "error")

                else:

                    telefono_normalizado = normalizar_telefono(f_telefono)

                    if f_nacimiento is not None:

                        try:

                            validar_mayoria_edad(f_nacimiento, f_autorizacion, hoy=hoy_chile())

                        except ValueError as e:

                            alert(mensaje_error(e), "error")

                        else:

                            edad_valor = calcular_edad(f_nacimiento, hoy=hoy_chile())

                            try:

                                datos = SimpleNamespace(

                                    nombre=f_nombre or None, apellido=f_apellido or None,

                                    telefono=telefono_normalizado or None, correo=f_correo or None,

                                    instagram=f_instagram or None, sexo=f_sexo or None,

                                    edad=edad_valor, ciudad=f_ciudad or None,

                                    medio_contacto=f_medio or None,

                                    fecha_nacimiento=f_nacimiento,

                                    autorizacion_tutor=f_autorizacion,

                                )

                                with get_db() as db:

                                    clientes_svc.actualizar_cliente(db, cliente_ficha_id, datos, id_usuario)

                                st.session_state["cliente_aviso"] = {
                                    "tipo": "success",
                                    "mensaje": "Cliente actualizado correctamente",
                                }
                                st.rerun()

                            except Exception as e:

                                alert(mensaje_error(e), "error")

                    else:

                        edad_valor = cliente_sel.get("edad")

                        try:

                            datos = SimpleNamespace(

                                nombre=f_nombre or None, apellido=f_apellido or None,

                                telefono=telefono_normalizado or None, correo=f_correo or None,

                                instagram=f_instagram or None, sexo=f_sexo or None,

                                edad=edad_valor, ciudad=f_ciudad or None,

                                medio_contacto=f_medio or None,

                                fecha_nacimiento=f_nacimiento,

                                autorizacion_tutor=f_autorizacion,

                            )

                            with get_db() as db:

                                clientes_svc.actualizar_cliente(db, cliente_ficha_id, datos, id_usuario)

                            st.session_state["cliente_aviso"] = {
                                "tipo": "success",
                                "mensaje": "Cliente actualizado correctamente",
                            }
                            st.rerun()

                        except Exception as e:
                            alert(mensaje_error(e), "error")



            if cancelar_ficha:

                st.session_state.cliente_ficha_id = None

                st.rerun()



        st.markdown('<hr class="divider">', unsafe_allow_html=True)



        # ============================================================

        # FILTRAR DATOS DEL CLIENTE

        # ============================================================

        cotizaciones_cliente = [

            c for c in todas_cotizaciones

            if c.get("id_cliente") == cliente_ficha_id

        ]



        ids_cots_cliente = {c.get("id_cotizacion") for c in cotizaciones_cliente}



        citas_cliente = [

            ci for ci in todas_citas

            if ci.get("id_cotizacion") in ids_cots_cliente

        ]



        # Pagos: obtener detalle de cada cotización para leer pagos

        pagos_cliente = []

        user = st.session_state.get("user")

        for cot in cotizaciones_cliente:

            try:

                detalle = cotizaciones_svc.obtener_detalle_cotizacion(cot["id_cotizacion"], user)

                if detalle and detalle.get("pagos"):

                    for p in detalle["pagos"]:

                        pagos_cliente.append({

                            **p,

                            "id_cotizacion": cot["id_cotizacion"],

                            "fecha_cotizacion": cot.get("created_at"),

                        })

            except Exception:

                pass

        # Resolver nombres de usuarios que registraron los pagos (evitar mostrar UUID crudo)
        ids_registra = sorted({p.get("id_usuario_registra") for p in pagos_cliente if p.get("id_usuario_registra")})
        nombres_usuarios = {}

        if ids_registra:
            try:
                with get_db() as db_res:
                    placeholders = ",".join(["%s"] * len(ids_registra))
                    with db_res.cursor() as cur_res:
                        cur_res.execute(
                            f"SELECT id_usuario, nombre FROM public.usuarios WHERE id_usuario IN ({placeholders})",
                            tuple(ids_registra),
                        )
                        for fila in cur_res.fetchall():
                            nombres_usuarios[fila["id_usuario"]] = fila["nombre"] or "—"
            except Exception:
                nombres_usuarios = {}


        # 2. RESUMEN COMERCIAL

        # ============================================================

        panel_title("Resumen comercial")

        total_cotizado = sum(c.get("monto_cotizado", 0) or 0 for c in cotizaciones_cliente)

        total_pagado = sum(p.get("monto", 0) for p in pagos_cliente)

        total_saldo = total_cotizado - total_pagado

        total_citas = len(citas_cliente)

        citas_agendadas = sum(1 for ci in citas_cliente if ci.get("estado_cita") == "Agendada")



        k1, k2, k3, k4 = st.columns(4)

        with k1:

            kpi_card("Cotizaciones", str(len(cotizaciones_cliente)))

        with k2:

            kpi_card("Monto cotizado", clp(total_cotizado))

        with k3:

            kpi_card("Total pagado", clp(total_pagado))

        with k4:

            kpi_card("Saldo pendiente", clp(total_saldo))



        k5, k6, k7, k8 = st.columns(4)

        with k5:

            kpi_card("Citas", str(total_citas))

        with k6:

            kpi_card("Citas agendadas", str(citas_agendadas))

        with k7:

            kpi_card("Pagos", str(len(pagos_cliente)))

        with k8:

            estado_promedio = "—"

            if cotizaciones_cliente:

                estados = [c.get("estado_caja") for c in cotizaciones_cliente if c.get("estado_caja")]

                estado_promedio = estados[0] if estados else "—"

            kpi_card("Estado", estado_promedio)



        st.markdown('<hr class="divider">', unsafe_allow_html=True)



        # ============================================================

        # 3. HISTORIAL DE COTIZACIONES

        # ============================================================

        panel_title("Historial de cotizaciones")



        if cotizaciones_cliente:

            cols_header = st.columns([1, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5])

            headers = ["Código", "Estado comercial", "Monto cotizado", "Total pagado", "Saldo pendiente", "Fecha", "Acciones"]

            for i, h in enumerate(headers):

                cols_header[i].markdown(f"**{h}**")



            for cot in cotizaciones_cliente:

                codigo = str(cot.get("id_cotizacion", ""))[:8]

                estado = cot.get("estado_caja") or "—"

                monto = cot.get("monto_cotizado", 0) or 0



                # Pagos de esta cotización

                cot_pagos = [p for p in pagos_cliente if p.get("id_cotizacion") == cot["id_cotizacion"]]

                cot_total_pagado = sum(p.get("monto", 0) for p in cot_pagos)

                cot_saldo = monto - cot_total_pagado

                fecha_cot = a_hora_chile(cot.get("created_at"))[:10]



                cols = st.columns([1, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5])

                cols[0].markdown(f"C-{codigo}")

                cols[1].markdown(estado_badge(estado), unsafe_allow_html=True)

                cols[2].markdown(f'<span class="monto">{clp(monto)}</span>', unsafe_allow_html=True)

                cols[3].markdown(f'<span class="monto">{clp(cot_total_pagado)}</span>', unsafe_allow_html=True)

                cols[4].markdown(f'<span class="monto">{clp(cot_saldo)}</span>', unsafe_allow_html=True)

                cols[5].markdown(fecha_cot)

                with cols[6]:

                    if st.button("Ver detalle", key=f"ver_cot_{cot.get('id_cotizacion')}", width='stretch'):

                        st.session_state.id_cotizacion_abierta = str(cot["id_cotizacion"])

                        st.session_state.page = "cotizacion"

                        st.session_state.cotizacion_estado = "ficha"

                        st.rerun()

        else:

            st.markdown(

                '<div class="estado-vacio"><p>Sin cotizaciones registradas.</p></div>',

                unsafe_allow_html=True,

            )



        st.markdown('<hr class="divider">', unsafe_allow_html=True)



        # ============================================================

        # 4. HISTORIAL DE CITAS

        # ============================================================

        panel_title("Historial de citas")



        if citas_cliente:

            # Ocultar columna Responsable para el tatuador (solo ve sus propios registros)
            mostrar_responsable = user.get("rol") != "tatuador"

            if mostrar_responsable:
                cols_header = st.columns([1.5, 1, 1.2, 1.5, 1.5])
                headers = ["Cotización", "Fecha", "Bloque", "Estado de cita", "Responsable"]
            else:
                cols_header = st.columns([1.5, 1, 1.2, 1.5])
                headers = ["Cotización", "Fecha", "Bloque", "Estado de cita"]

            for i, h in enumerate(headers):

                cols_header[i].markdown(f"**{h}**")



            for ci in citas_cliente:

                cot_id = ci.get("id_cotizacion", "")

                cot_codigo = str(cot_id)[:8] if cot_id else "—"

                fecha = str(ci.get("fecha_cita", ""))[:10] if ci.get("fecha_cita") else "—"

                bloque = ci.get("hora_bloque", "—") or "—"

                estado_ci = ci.get("estado_cita") or "—"

                responsable = ci.get("tatuador_nombre") or "—"



                if mostrar_responsable:
                    cols = st.columns([1.5, 1, 1.2, 1.5, 1.5])
                    cols[0].markdown(f"C-{cot_codigo}")
                    cols[1].markdown(fecha)
                    cols[2].markdown(bloque)
                    cols[3].markdown(estado_badge(estado_ci), unsafe_allow_html=True)
                    cols[4].markdown(responsable)
                else:
                    cols = st.columns([1.5, 1, 1.2, 1.5])
                    cols[0].markdown(f"C-{cot_codigo}")
                    cols[1].markdown(fecha)
                    cols[2].markdown(bloque)
                    cols[3].markdown(estado_badge(estado_ci), unsafe_allow_html=True)

        else:

            st.markdown(

                '<div class="estado-vacio"><p>Sin citas registradas.</p></div>',

                unsafe_allow_html=True,

            )



        st.markdown('<hr class="divider">', unsafe_allow_html=True)



        # ============================================================

        # 5. HISTORIAL DE PAGOS

        # ============================================================

        panel_title("Historial de pagos")



        if pagos_cliente:

            cols_header = st.columns([1.5, 1.5, 1.5, 2, 1.5])

            headers = ["Cotización", "Fecha", "Tipo", "Monto", "Registrado por"]

            for i, h in enumerate(headers):

                cols_header[i].markdown(f"**{h}**")



            for p in pagos_cliente:

                cot_id = p.get("id_cotizacion", "")

                cot_codigo = str(cot_id)[:8] if cot_id else "—"

                fecha_pago = a_hora_chile(p.get("fecha_pago"))[:10]

                tipo = p.get("tipo_pago", "—") or "—"

                monto = p.get("monto", 0) or 0

                usuario_registra = nombres_usuarios.get(p.get("id_usuario_registra")) or p.get("nombre_usuario") or str(p.get("id_usuario_registra") or "—")



                cols = st.columns([1.5, 1.5, 1.5, 2, 1.5])

                cols[0].markdown(f"C-{cot_codigo}")

                cols[1].markdown(fecha_pago)

                cols[2].markdown(tipo)

                cols[3].markdown(f'<span class="monto">{clp(monto)}</span>', unsafe_allow_html=True)

                cols[4].markdown(str(usuario_registra))

        else:

            st.markdown(

                '<div class="estado-vacio"><p>Sin pagos registrados.</p></div>',

                unsafe_allow_html=True,

            )



        st.markdown('<hr class="divider">', unsafe_allow_html=True)



        # ============================================================

        # 6. OBSERVACIONES Y SATISFACCIÓN

        # ============================================================

        panel_title("Observaciones y satisfacción")



        # Recopilar observaciones y encuesta de las cotizaciones del cliente

        obs_texts = []

        enc_values = []

        for cot in cotizaciones_cliente:

            obs = cot.get("observaciones")

            if obs:

                obs_texts.append(obs)

            enc = cot.get("resultado_encuesta")

            if enc is not None and isinstance(enc, (int, float)) and 1 <= enc <= 5:

                enc_values.append(enc)



        col_obs1, col_obs2 = st.columns(2)

        with col_obs1:

            st.markdown('<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Observaciones</div>', unsafe_allow_html=True)

            if obs_texts:

                for i, obs in enumerate(obs_texts):

                    st.markdown(f'<div style="color:#ffffff;font-size:0.875rem;margin-bottom:0.5rem;">• {obs}</div>', unsafe_allow_html=True)

            else:

                st.markdown('<div style="color:#8b949e;font-size:0.875rem;">Sin observaciones registradas.</div>', unsafe_allow_html=True)



        with col_obs2:

            st.markdown('<div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Resultado encuesta</div>', unsafe_allow_html=True)

            if enc_values:

                enc_nums = [int(v) for v in enc_values if isinstance(v, (int, float)) or (isinstance(v, str) and v.strip().isdigit())]
                prom = (sum(enc_nums) / len(enc_nums)) if enc_nums else None

                estrellas = "★" * int(round(prom)) + "☆" * (5 - int(round(prom)))

                st.markdown(f'<div style="color:#ffffff;font-size:1.5rem;font-weight:700;">{prom:.1f} / 5</div>', unsafe_allow_html=True)

                st.markdown(f'<div style="color:#f5a623;font-size:1.25rem;">{estrellas}</div>', unsafe_allow_html=True)

                st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;">{len(enc_values)} respuesta(s)</div>', unsafe_allow_html=True)

            else:

                st.markdown('<div style="color:#8b949e;font-size:0.875rem;">Sin encuestas registradas.</div>', unsafe_allow_html=True)



        nuevo_obs = st.text_area("Nueva observación", key="ficha_nueva_obs", placeholder="Agregar observación...")

        nueva_enc = st.number_input("Resultado encuesta 1-5", min_value=1, max_value=5, value=None, key="ficha_nueva_enc")



        col_guardar_obs, col_volver = st.columns(2)

        with col_guardar_obs:

            if st.button("Guardar observación", type="primary", key="ficha_guardar_obs", width='stretch'):

                alert("La edición de observaciones se realiza desde la ficha de cotización.", "info")

        with col_volver:

            if st.button("← Volver al listado", type="secondary", key="ficha_volver_listado", width='stretch'):

                st.session_state.cliente_ficha_id = None

                st.rerun()



        return



    # ============================================================

    # LISTADO DE CLIENTES (vista principal)

    # ============================================================

    pagina_header(

        "Ficha de cliente",

        "Contacto y relaciones con sus cotizaciones, sesiones y pagos",
    )


    st.caption(
        "Editar el contacto no cambia la historia. "
        "Los pagos, cotizaciones y citas anteriores conservan sus registros. "
        "Esta ficha no tiene Activo/Inactivo; ese atributo corresponde a usuarios."
    )





    # ============================================================

    # BUSCADOR Y FILTROS SUPERIORES

    # ============================================================

    col_busq, col_filt_ciudad, col_filt_medio = st.columns([3, 1, 1])



    with col_busq:

        busca_cliente = st.text_input(

            "Buscar cliente por nombre, apellido, teléfono o correo",

            key="clientes_busca_texto",

            placeholder="Buscar cliente por nombre, apellido, teléfono o correo",

        )



    with col_filt_ciudad:

        ciudades = sorted({c.get("ciudad", "") for c in clientes_todos if c.get("ciudad")})

        filtro_ciudad = st.selectbox(

            "Ciudad",

            ["Todas"] + ciudades,

            key="clientes_filtro_ciudad",

        )



    with col_filt_medio:

        medios = sorted({c.get("medio_contacto", "") for c in clientes_todos if c.get("medio_contacto")})

        filtro_medio = st.selectbox(

            "Medio de contacto",

            ["Todos"] + medios,

            key="clientes_filtro_medio",

        )



    # ============================================================

    # FILTRADO EN MEMORIA (sin tocar servicios ni BD)

    # ============================================================

    clientes_filtrados = []

    for c in clientes_todos:

        nombre_completo = f"{c.get('nombre', '')} {c.get('apellido', '')}".strip()

        telefono = c.get("telefono") or ""

        correo = c.get("correo") or ""



        coincide_texto = True

        if busca_cliente:

            texto = busca_cliente.strip().lower()

            coincide_texto = (

                texto in nombre_completo.lower()

                or texto in telefono.lower()

                or texto in correo.lower()

            )



        coincide_ciudad = True

        if filtro_ciudad != "Todas":

            coincide_ciudad = c.get("ciudad") == filtro_ciudad



        coincide_medio = True

        if filtro_medio != "Todos":

            coincide_medio = c.get("medio_contacto") == filtro_medio



        if coincide_texto and coincide_ciudad and coincide_medio:

            clientes_filtrados.append(c)



    total_registros = len(clientes_filtrados)

    total_paginas = max(1, (total_registros + PAGE_SIZE - 1) // PAGE_SIZE)



    if st.session_state.clientes_page > total_paginas:

        st.session_state.clientes_page = total_paginas

    if st.session_state.clientes_page < 1:

        st.session_state.clientes_page = 1



    inicio = (st.session_state.clientes_page - 1) * PAGE_SIZE

    fin = inicio + PAGE_SIZE

    clientes_pagina = clientes_filtrados[inicio:fin]



    # ============================================================

    # LISTADO DE CLIENTES (tabla paginada)

    # ============================================================

    panel_title("Listado de Clientes")



    rol_tatuador = user.get("rol") == "tatuador"



    def _mascarar_telefono(tel):
        if not tel:
            return "—"
        return str(tel)



    def _mascarar_correo(correo):
        if not correo:
            return "—"
        return str(correo)



    if clientes_filtrados:

        cols_header = st.columns([1.5, 1.2, 1.2, 1.5, 1.2, 1.2, 1, 1])

        headers = ["Nombre", "Apellido", "Teléfono", "Correo", "Ciudad", "Medio", "Cotizaciones", "Acción"]

        for i, h in enumerate(headers):

            cols_header[i].markdown(f"**{h}**")



        for c in clientes_pagina:

            nombre = c.get("nombre", "") or ""

            apellido = c.get("apellido", "") or ""

            telefono = c.get("telefono", "—") or "—"

            correo = c.get("correo", "—") or "—"

            telefono = _mascarar_telefono(telefono)

            correo = _mascarar_correo(correo)

            ciudad = c.get("ciudad", "—") or "—"

            medio = c.get("medio_contacto", "—") or "—"

            id_cliente = c.get("id_cliente", "")



            # Contar cotizaciones de este cliente

            cot_count = sum(1 for cot in todas_cotizaciones if cot.get("id_cliente") == id_cliente)



            cols = st.columns([1.5, 1.2, 1.2, 1.5, 1.2, 1.2, 1, 1])

            cols[0].markdown(nombre)

            cols[1].markdown(apellido)

            cols[2].markdown(telefono)

            cols[3].markdown(correo)

            cols[4].markdown(ciudad)

            cols[5].markdown(medio)

            cols[6].markdown(str(cot_count))

            with cols[7]:

                if st.button("Abrir →", key=f"abrir_cliente_{id_cliente}", width='stretch'):

                    st.session_state.cliente_ficha_id = id_cliente

                    st.rerun()



        # Paginación inferior

        inicio_mostrar = inicio + 1

        fin_mostrar = min(fin, total_registros)



        col_pag_info, col_pag_btns = st.columns([2, 1])

        with col_pag_info:

            st.markdown(

                f'<div style="color:#a1a1aa;font-size:0.75rem;">'

                f'Mostrando {inicio_mostrar}–{fin_mostrar} de {total_registros} registros</div>',

                unsafe_allow_html=True,

            )

            st.markdown(

                f'<div style="color:#a1a1aa;font-size:0.75rem;">'

                f'Página {st.session_state.clientes_page} de {total_paginas}</div>',

                unsafe_allow_html=True,

            )

        with col_pag_btns:

            col_ant, col_sig = st.columns(2)

            with col_ant:

                if st.button("← Anterior", key="clientes_pag_ant", disabled=(st.session_state.clientes_page <= 1), width='stretch'):

                    st.session_state.clientes_page -= 1

                    st.rerun()

            with col_sig:

                if st.button("Siguiente →", key="clientes_pag_sig", disabled=(st.session_state.clientes_page >= total_paginas), width='stretch'):

                    st.session_state.clientes_page += 1

                    st.rerun()

    else:

        sin_filtros = (
            not busca_cliente
            and filtro_ciudad == "Todas"
            and filtro_medio == "Todos"
        )
        if sin_filtros:
            st.markdown(
                '<div class="estado-vacio"><p>No hay clientes registrados.</p></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="estado-vacio"><p>No hay clientes que coincidan con los filtros.</p></div>',
                unsafe_allow_html=True,
            )

