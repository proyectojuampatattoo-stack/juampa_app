import streamlit as st
from utils.db import get_db
from utils.session import is_dueno
from components.kpi_cards import panel_title, alert, pagina_header
from theme import load_theme
from datetime import date
from app.services import reportes as reportes_svc


def render():
    load_theme()

    user = st.session_state.get("user")
    if not user:
        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
        return

    if not is_dueno():
        st.markdown(
            '<div class="alert alert-error">Solo el dueño puede descargar reportes.</div>',
            unsafe_allow_html=True,
        )
        if st.button("Volver al Inicio", type="secondary", width='stretch'):
            st.session_state.page = "inicio"
            st.rerun()
        return

    pagina_header("Descarga de Reporte Mensual")

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title("Filtro de Período")
    st.markdown('<div style="background:#111827;border:1px solid rgba(255,255,255,0.08);border-radius:10px;padding:1.1rem 1.25rem;margin-bottom:0.5rem;">', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        fecha_inicio = st.date_input("Fecha Inicio", value=date.today().replace(day=1), key="rep_inicio")
    with col2:
        fecha_fin = st.date_input("Fecha Fin", value=date.today(), key="rep_fin")



    st.markdown('</div>', unsafe_allow_html=True)

    if st.button("Generar Reporte", type="primary", width='stretch', key="rep_generar"):
        try:
            with get_db() as db:
                data = reportes_svc.obtener_reporte_mensual(db, fecha_inicio, fecha_fin, user)
            st.success(f"Reporte generado: {len(data.get('cotizaciones', []))} cotizaciones")

            col_k1, col_k2, col_k3 = st.columns(3)
            with col_k1:
                st.metric("Total Cotizado", f"${data.get('total_cotizado', 0):,.0f}")
            with col_k2:
                st.metric("Total Pagado", f"${data.get('total_pagado', 0):,.0f}")
            with col_k3:
                st.metric("Cuentas por Cobrar", f"${data.get('total_cotizado', 0) - data.get('total_pagado', 0):,.0f}")

            panel_title("Detalle de Cotizaciones")
            st.markdown('<div style="background:#111827;border:1px solid rgba(255,255,255,0.08);border-radius:10px;padding:1.1rem 1.25rem;margin-bottom:0.5rem;">', unsafe_allow_html=True)
            cots = data.get("cotizaciones", [])
            if cots:
                from components.tables import render_tabla_estilizada

                tabla_cots = []
                for c in cots:
                    codigo = str(c.get("id_cotizacion", ""))[:8]
                    cliente = f"{c.get('cliente_nombre','')} {c.get('cliente_apellido','')}".strip() or "Sin cliente"
                    estilo = c.get("estilo", "—")
                    zona = c.get("zona_cuerpo", "—")
                    tamano = c.get("tamano", "—")
                    tatuador = c.get("tatuador_nombre", "—")
                    monto = c.get("monto_cotizado", 0)
                    estado = c.get("estado_caja", "—")
                    total_pagado = c.get("total_pagado", 0)
                    saldo = c.get("saldo_pendiente", 0)
                    tabla_cots.append({
                        "Código": f"C-{codigo}",
                        "Cliente": cliente,
                        "Estilo": estilo,
                        "Zona": zona,
                        "Tamaño": tamano,
                        "Tatuador": tatuador,
                        "Monto": f"${monto:,.0f}",
                        "Estado": estado,
                        "Pagado": f"${total_pagado:,.0f}",
                        "Saldo": f"${saldo:,.0f}",
                    })

                render_tabla_estilizada(tabla_cots, key="tabla_reporte_cotizaciones")

                csv = "id_cotizacion,cliente_nombre,cliente_apellido,estilo,zona_cuerpo,tamano,tatuador_nombre,monto_cotizado,estado_caja,total_pagado,saldo_pendiente\n"
                for c in cots:
                    csv += (
                        f"{c.get('id_cotizacion','')},{c.get('cliente_nombre','')},{c.get('cliente_apellido','')},"
                        f"{c.get('estilo','')},{c.get('zona_cuerpo','')},{c.get('tamano','')},"
                        f"{c.get('tatuador_nombre','')},{c.get('monto_cotizado',0)},{c.get('estado_caja','')},"
                        f"{c.get('total_pagado',0)},{c.get('saldo_pendiente',0)}\n"
                    )
                st.download_button(
                    label="Descargar Reporte CSV",
                    data=csv,
                    file_name=f"reporte_mensual_{fecha_inicio}_a_{fecha_fin}.csv",
                    mime="text/csv",
                    type="primary",
                    width='stretch',
                )
            else:
                st.info("No hay cotizaciones en el período seleccionado.")
            st.markdown('</div>', unsafe_allow_html=True)
        except Exception as e:
            alert(str(e), "error")


    st.divider()

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title("Origen de Datos")
    st.markdown('<div style="background:#111827;border:1px solid rgba(255,255,255,0.08);border-radius:10px;padding:1.1rem 1.25rem;margin-bottom:0.5rem;">', unsafe_allow_html=True)
    st.markdown(
        '<p style="color:#a1a1aa; font-size:0.875rem; margin-bottom:1rem;">Cada columna proviene de las vistas de Supabase: vw_reporte_cotizaciones, vw_dashboard_kpis, vw_importes_por_estilo.</p>',
        unsafe_allow_html=True,
    )
    st.markdown('</div>', unsafe_allow_html=True)
