import streamlit as st
import io
import pandas as pd
from utils.db import get_db
from utils.session import is_dueno
from components.kpi_cards import panel_title, alert, pagina_header
from theme import load_theme
from utils.formato import hoy_chile
from app.services import reportes as reportes_svc


def render():
    load_theme()

    user = st.session_state.get("user")
    if not user:
        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
        return

    if not is_dueno():
        alert("Solo el dueño puede descargar reportes.", "error")
        if st.button("Volver al Inicio", type="secondary", width='stretch'):
            st.session_state.page = "inicio"
            st.rerun()
        return

    pagina_header("Descarga de Reporte Mensual")
    st.markdown(
        '<p class="page-subtitle">Consulta el resumen financiero (total cotizado, pagos recibidos y cuentas por cobrar) y exporta el detalle de cotizaciones del rango de fechas seleccionado.</p>',
        unsafe_allow_html=True,
    )

    panel_title("Filtro de Período")
    col1, col2 = st.columns(2)
    fecha_hoy = hoy_chile()
    with col1:
        fecha_inicio = st.date_input("Fecha Inicio", value=fecha_hoy.replace(day=1), key="rep_inicio", format="YYYY/MM/DD")
    with col2:
        fecha_fin = st.date_input("Fecha Fin", value=fecha_hoy, key="rep_fin", format="YYYY/MM/DD")

    st.markdown('<div style="height:0.75rem;"></div>', unsafe_allow_html=True)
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

                df_reporte = pd.DataFrame(tabla_cots)
                buffer = io.BytesIO()
                df_reporte.to_excel(buffer, index=False, engine="openpyxl")
                buffer.seek(0)
                st.download_button(
                    label="Descargar Reporte Excel",
                    data=buffer,
                    file_name=f"reporte_mensual_{fecha_inicio}_a_{fecha_fin}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="primary",
                    width='stretch',
                )
            else:
                st.info("No hay cotizaciones en el período seleccionado.")
        except Exception as e:
            alert(str(e), "error")

    st.markdown('<div style="height:0.75rem;"></div>', unsafe_allow_html=True)
    st.divider()

    panel_title("Información del Reporte")
    st.markdown(
        '<p style="color:#a1a1aa; font-size:0.875rem; margin-bottom:1rem;">Los montos consideran las cotizaciones creadas dentro del período seleccionado, los abonos y saldos registrados en caja, y el saldo pendiente por cobrar. El detalle se puede descargar en Excel.</p>',
        unsafe_allow_html=True,
    )
