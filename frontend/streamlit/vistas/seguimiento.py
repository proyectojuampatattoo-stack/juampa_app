import streamlit as st
import urllib.parse
import re
import html
from utils.db import get_db
from components.kpi_cards import panel_title, alert, pagina_header, kpi_card, estado_badge
from theme import load_theme
from app.services import dashboard as dash_svc
from app.services import reactivaciones as reactivaciones_svc
from app.services import cotizaciones as cotizaciones_svc
from utils.session import is_dueno
from utils.formato import clp, hoy_chile


def render():
    load_theme()

    user = st.session_state.get("user")
    if not user:
        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
        return

    rol = user.get("rol")

    pagina_header(
        "Seguimientos Pendientes",
        "Gestión manual de cotizaciones sin abono, recordatorios y encuestas por WhatsApp.",
    )

    try:
        with get_db() as db:
            reactivaciones_svc.generar_pendientes(db, user)
            datos = dash_svc.obtener_seguimientos(db, user)
            # Cargar motivos reales desde la tabla motivos
            motivos = db.execute(
                "SELECT id_motivo, descripcion FROM public.motivos ORDER BY id_motivo"
            ).fetchall()
    except Exception as e:
        alert(str(e), "error")
        return

    opciones_motivo = [(m.get("descripcion", ""), m.get("id_motivo")) for m in motivos]

    cots = datos.get("cotizaciones_sin_abono", [])
    recs = datos.get("recordatorios_manana", [])
    encs = datos.get("encuestas_pendientes", [])

    # Estado para cierre de tarea
    if "cerrar_id" not in st.session_state:
        st.session_state.cerrar_id = None
    if "cerrar_tipo" not in st.session_state:
        st.session_state.cerrar_tipo = None

    if st.session_state.pop("_envio_confirmado", False):
        st.rerun()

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

    # ============================================================
    # PANEL DE COTIZACIONES VENCIDAS (solo dueño)
    # ============================================================
    if is_dueno():
        try:
            with get_db() as db:
                vencidas = cotizaciones_svc.obtener_cotizaciones_vencidas(db, user)
        except Exception as e:
            alert(str(e), "error")
            vencidas = []
        panel_title("Cotizaciones vencidas")
        if vencidas:
            st.caption(
                f"{len(vencidas)} cotización(es) sin pago y sin movimiento en los últimos "
                f"{cotizaciones_svc.DIAS_VENCIMIENTO} días."
            )
            confirmar = st.checkbox("Confirmo cancelarlas", key="chk_confirmar_vencidas")
            if st.button(
                "Cancelar cotizaciones vencidas",
                key="btn_cancelar_vencidas",
                type="primary",
                width='stretch',
                disabled=not confirmar,
            ):
                try:
                    with get_db() as db:
                        res = cotizaciones_svc.vencer_cotizaciones(db, user)
                    st.success(
                        f"{res['vencidas']} cotización(es) vencida(s) cancelada(s)."
                    )
                    st.rerun()
                except Exception as e:
                    alert(str(e), "error")
        else:
            st.caption("No hay cotizaciones vencidas.")

    st.markdown('<hr class="divider">', unsafe_allow_html=True)

    def whatsapp_link(telefono, texto):
        if not telefono:
            return ""
        # Solo digitos para wa.me (sin "+" ni espacios)
        tel_digits = re.sub(r"\D", "", str(telefono))
        if not tel_digits:
            return ""
        texto_cod = urllib.parse.quote(texto)
        return f'<a href="https://wa.me/{tel_digits}?text={texto_cod}" target="_blank" style="color:var(--accent-color); text-decoration:none; font-weight:600;">📱</a>'

    def confirmar_envio(id_reactivacion, widget_key=None):
        try:
            with get_db() as db:
                res = reactivaciones_svc.confirmar_envio(db, id_reactivacion, user)
            if res:
                if widget_key and widget_key in st.session_state:
                    del st.session_state[widget_key]
                st.session_state["_envio_confirmado"] = True
        except Exception as e:
            alert(str(e), "error")

    def cerrar_tarea(id_reactivacion, id_motivo_cierre):
        try:
            with get_db() as db:
                res = reactivaciones_svc.cerrar_con_motivo(
                    db, id_reactivacion, id_motivo_cierre, user.get("id_usuario")
                )
            if res:
                st.session_state.cerrar_id = None
                st.session_state.cerrar_tipo = None
                for key in (
                    f"env_{id_reactivacion}",
                    f"env_rec_{id_reactivacion}",
                    f"env_enc_{id_reactivacion}",
                ):
                    if key in st.session_state:
                        del st.session_state[key]
                st.rerun()
        except Exception as e:
            alert(str(e), "error")

    # ============================================================
    # Panel de cierre (único, se muestra cuando se pulsa Cerrar)
    # ============================================================
    if st.session_state.cerrar_id:
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        panel_title(
            "Cerrar "
            + {
                "reaccion": "Reactivacion",
                "recordatorio": "Recordatorio de cita",
                "encuesta": "Encuesta de satisfaccion",
            }.get(st.session_state.cerrar_tipo, "tarea")
        )
        with st.container(border=True):
            col_m, col_conf, col_cancel = st.columns([2, 1, 1])
            with col_m:
                st.selectbox(
                    "Motivo de cierre",
                    [o[0] for o in opciones_motivo] if opciones_motivo else ["Sin motivos"],
                    index=None,
                    placeholder="Elige una opción",
                    key="cerrar_motivo_select",
                    width='stretch',
                )
            with col_conf:
                if st.button(
                    "Confirmar cierre", key="btn_confirmar_cierre", type="primary", width='stretch'
                ):
                    motivo_desc = st.session_state.get("cerrar_motivo_select", "")
                    id_motivo = dict(opciones_motivo).get(motivo_desc) if opciones_motivo else None
                    if id_motivo is not None:
                        cerrar_tarea(st.session_state.cerrar_id, id_motivo)
                    else:
                        alert("Selecciona un motivo válido.", "error")
            with col_cancel:
                if st.button("Cancelar", key="btn_cancelar_cierre", type="secondary", width='stretch'):
                    st.session_state.cerrar_id = None
                    st.session_state.cerrar_tipo = None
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

        for c in cots:
            nombre = c.get("cliente_nombre", "")
            apellido = c.get("cliente_apellido", "")
            telefono = c.get("telefono", "")
            id_cot = c.get("id_cotizacion", "")
            id_rea = c.get("id_reactivacion", "")
            monto = c.get("monto_cotizado", 0)
            estado = c.get("estado_caja", "")
            dias = c.get("dias_sin_abono", 0)
            saldo = monto

            texto = f"Hola {nombre} {apellido}, te escribimos desde Juampa Tattoo. Vimos que tu cotización de {clp(monto)} lleva {dias} días pendiente de abono. ¿Te gustaría reservar tu hora con el abono inicial de $20.000 o resolver alguna duda sobre tu diseño? ¡Quedamos atentos!"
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
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">{clp(monto)}</div>', unsafe_allow_html=True)
            with col_sal:
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">{clp(saldo)}</div>', unsafe_allow_html=True)
            with col_dias:
                st.markdown(f'<div style="color:#a1a1aa;font-size:0.8rem;">{dias}</div>', unsafe_allow_html=True)
            with col_wa:
                st.markdown(link, unsafe_allow_html=True)
            with col_env:
                id_rea = c.get("id_reactivacion")
                if id_rea:
                    st.checkbox(
                        "Enviado",
                        key=f"env_{id_rea}",
                        label_visibility="collapsed",
                        on_change=confirmar_envio,
                        args=(id_rea, f"env_{id_rea}"),
                    )
                else:
                    st.checkbox(
                        "Enviado",
                        key=f"env_{id_cot}",
                        label_visibility="collapsed",
                        disabled=True,
                    )
            with col_cerr:
                id_rea = c.get("id_reactivacion")
                if id_rea:
                    if st.button("❌", key=f"cerrar_{id_rea}", width='stretch'):
                        st.session_state.cerrar_id = id_rea
                        st.session_state.cerrar_tipo = "reaccion"
                        st.rerun()
                else:
                    st.button("❌", key=f"cerrar_{id_cot}", width='stretch', disabled=True)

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
        # Encabezados de columna (Responsable solo visible para dueño)
        mostrar_resp = rol != "tatuador"
        if mostrar_resp:
            cols_spec = [1.8, 1, 1.2, 0.9, 1, 0.7, 0.8, 0.9]
            header_labels = [
                ("Cliente", None),
                ("Cotización", None),
                ("Fecha", None),
                ("Bloque", None),
                ("Responsable", None),
                ("WhatsApp", None),
                ("Enviado", None),
                ("Cerrar", None),
            ]
        else:
            cols_spec = [1.8, 1, 1.2, 0.9, 0.7, 0.8, 0.9]
            header_labels = [
                ("Cliente", None),
                ("Cotización", None),
                ("Fecha", None),
                ("Bloque", None),
                ("WhatsApp", None),
                ("Enviado", None),
                ("Cerrar", None),
            ]
        header_cols = st.columns(cols_spec)
        header_texts = {
            "Cliente": "Cliente",
            "Cotización": "Cotización",
            "Fecha": "Fecha",
            "Bloque": "Bloque",
            "Responsable": "Responsable",
            "WhatsApp": "WhatsApp",
            "Enviado": "Enviado",
            "Cerrar": "Cerrar",
        }
        for col, (label, _) in zip(header_cols, header_labels):
            with col:
                st.markdown(
                    f'<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">{header_texts[label]}</div>',
                    unsafe_allow_html=True,
                )

        for r in recs:
            nombre = r.get("cliente_nombre", "")
            apellido = r.get("cliente_apellido", "")
            telefono = r.get("telefono", "")
            id_cot = r.get("id_cotizacion", "")
            id_rea = r.get("id_reactivacion", "")
            monto = r.get("monto_cotizado", 0)
            fecha_gen = str(r.get("fecha_generacion", ""))[:10] if r.get("fecha_generacion") else "—"
            fecha_cita = str(r.get("fecha_cita", ""))[:10] if r.get("fecha_cita") else "—"
            hora_cita = str(r.get("hora_bloque", ""))[:5] if r.get("hora_bloque") else "—"

            texto = f"Hola {nombre} {apellido}, te recordamos desde Juampa Tattoo que mañana ({fecha_cita} a las {hora_cita}) tienes tu cita de tatuaje por {clp(monto)}. ¿Nos confirmas si asistirás? ¡Te esperamos!"
            link = whatsapp_link(telefono, texto)

            if mostrar_resp:
                row_cols = st.columns(cols_spec)
                col_cli, col_cot, col_fec, col_blo, col_res, col_wa, col_env, col_cerr = row_cols
            else:
                row_cols = st.columns(cols_spec)
                col_cli, col_cot, col_fec, col_blo, col_wa, col_env, col_cerr = row_cols

            with col_cli:
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">{nombre} {apellido}</div>', unsafe_allow_html=True)
            with col_cot:
                st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;">C-{str(id_cot)[:8]}</div>', unsafe_allow_html=True)
            with col_fec:
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">{fecha_cita}</div>', unsafe_allow_html=True)
            with col_blo:
                st.markdown(f'<div style="color:#a1a1aa;font-size:0.8rem;">{hora_cita}</div>', unsafe_allow_html=True)
            if mostrar_resp:
                with col_res:
                    st.markdown(f'<div style="color:#a1a1aa;font-size:0.8rem;">{html.escape(r.get("responsable_nombre") or "—")}</div>', unsafe_allow_html=True)
            with col_wa:
                st.markdown(link, unsafe_allow_html=True)
            with col_env:
                st.checkbox(
                    "Enviado",
                    key=f"env_rec_{id_rea}",
                    label_visibility="collapsed",
                    on_change=confirmar_envio,
                    args=(id_rea, f"env_rec_{id_rea}"),
                )
            with col_cerr:
                if st.button("❌", key=f"cerrar_rec_{id_rea}", width='stretch'):
                    st.session_state.cerrar_id = id_rea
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
        h_cli, h_cot, h_fec, h_res, h_resp, h_wa, h_env, h_cerr = st.columns(
            [1.8, 1, 1.2, 1, 1, 0.7, 0.8, 0.9]
        )
        with h_cli:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Cliente</div>', unsafe_allow_html=True)
        with h_cot:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Cotización</div>', unsafe_allow_html=True)
        with h_fec:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Fecha finalización</div>', unsafe_allow_html=True)
        with h_res:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Resultado encuesta</div>', unsafe_allow_html=True)
        with h_resp:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Responsable</div>', unsafe_allow_html=True)
        with h_wa:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">WhatsApp</div>', unsafe_allow_html=True)
        with h_env:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Enviado</div>', unsafe_allow_html=True)
        with h_cerr:
            st.markdown('<div style="color:#a1a1aa;font-size:0.7rem;text-transform:uppercase;font-weight:600;">Cerrar</div>', unsafe_allow_html=True)

        for e in encs:
            nombre = e.get("cliente_nombre", "")
            apellido = e.get("cliente_apellido", "")
            telefono = e.get("telefono", "")
            id_cot = e.get("id_cotizacion", "")
            id_rea = e.get("id_reactivacion", "")
            monto = e.get("monto_cotizado", 0)
            fecha_gen = str(e.get("fecha_generacion", ""))[:10] if e.get("fecha_generacion") else "—"
            fecha_cita = str(e.get("fecha_cita", ""))[:10] if e.get("fecha_cita") else "—"
            responsable = e.get("responsable_nombre") or "—"

            texto = f"Hola {nombre} {apellido}, ¿cómo vas con tu tatuaje? En Juampa Tattoo nos importa mucho tu experiencia y cómo quedó el trabajo. ¿Podrías calificarnos del 1 al 5 (donde 1 es muy insatisfecho y 5 es excelente)? ¡Muchas gracias por confiar en el estudio!"
            link = whatsapp_link(telefono, texto)

            col_cli, col_cot, col_fec, col_res, col_resp, col_wa, col_env, col_cerr = st.columns(
                [1.8, 1, 1.2, 1, 1, 0.7, 0.8, 0.9]
            )

            with col_cli:
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">{nombre} {apellido}</div>', unsafe_allow_html=True)
            with col_cot:
                st.markdown(f'<div style="color:#a1a1aa;font-size:0.75rem;">C-{str(id_cot)[:8]}</div>', unsafe_allow_html=True)
            with col_fec:
                st.markdown(f'<div style="color:#ffffff;font-size:0.85rem;">{fecha_cita}</div>', unsafe_allow_html=True)
            with col_res:
                nota_key = f"enc_nota_{id_rea}"
                saved_key = f"enc_saved_{id_rea}"
                nota_guardada = st.session_state.get(saved_key)
                if nota_guardada is not None:
                    st.markdown(
                        f'<div style="color:#00d084;font-weight:600;">{nota_guardada}</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    nota = st.selectbox(
                        "Nota",
                        options=[1, 2, 3, 4, 5],
                        index=None,
                        placeholder="1-5",
                        key=nota_key,
                        label_visibility="collapsed",
                    )
                    if st.button(
                        "Guardar", key=f"enc_guardar_{id_rea}", width='stretch'
                    ):
                        if nota is None:
                            alert("Selecciona una nota del 1 al 5.", "error")
                        else:
                            try:
                                with get_db() as db:
                                    reactivaciones_svc.guardar_resultado_encuesta(
                                        db, user, id_rea, int(nota)
                                    )
                                st.session_state[saved_key] = int(nota)
                                st.rerun()
                            except Exception as e:
                                alert(str(e), "error")
            with col_resp:
                st.markdown(f'<div style="color:#a1a1aa;font-size:0.8rem;">{responsable}</div>', unsafe_allow_html=True)
            with col_wa:
                st.markdown(link, unsafe_allow_html=True)
            with col_env:
                st.checkbox(
                    "Enviado",
                    key=f"env_enc_{id_rea}",
                    label_visibility="collapsed",
                    on_change=confirmar_envio,
                    args=(id_rea, f"env_enc_{id_rea}"),
                )
            with col_cerr:
                if st.button("❌", key=f"cerrar_enc_{id_rea}", width='stretch'):
                    st.session_state.cerrar_id = id_rea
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

