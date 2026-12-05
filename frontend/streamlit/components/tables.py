import streamlit as st
import pandas as pd


MONTO_KEYWORDS = ("monto", "total", "saldo", "pagado", "abono", "cobrar", "valor", "precio")


def render_table(data, key="tabla"):
    if not data:
        st.info("No hay datos disponibles.")
        return
    st.dataframe(data, width='stretch', key=key, hide_index=True)


def render_tabla_estilizada(data, key="tabla", class_name=None, titulo=None, subtitulo=None):
    """Renderiza una lista de dicts como tabla HTML estilizada con badges de estado
    y montos alineados a la derecha."""
    if not data:
        st.markdown(
            '<div class="estado-vacio"><p>No hay datos disponibles.</p></div>',
            unsafe_allow_html=True,
        )
        return

    df = pd.DataFrame(data)

    # Detectar columnas de monto para alinear a la derecha
    monto_cols = set()
    for col in df.columns:
        col_lower = str(col).lower()
        if any(k in col_lower for k in MONTO_KEYWORDS):
            monto_cols.add(col)

    table_classes = "tabla-estilizada"
    if class_name:
        table_classes += f" {class_name}"

    html = []
    if titulo:
        html.append(
            f'<div style="color:#F8FAFC;font-size:1rem;font-weight:700;margin-bottom:0.25rem;letter-spacing:-0.01em;">{titulo}</div>'
        )
        if subtitulo:
            html.append(
                f'<div style="color:#A1A1AA;font-size:0.75rem;margin:0 0 0.75rem 0;">{subtitulo}</div>'
            )

    html.append(f'<table class="{table_classes}">')
    html.append("<thead><tr>")
    for col in df.columns:
        align = ' style="text-align:right;"' if col in monto_cols else ""
        html.append(f"<th{align}>{str(col).upper()}</th>")
    html.append("</tr></thead><tbody>")

    for _, fila in df.iterrows():
        html.append("<tr>")
        for col in df.columns:
            val = fila[col]
            celda = str(val) if val is not None else "—"
            # Si la columna parece un estado, envolver en badge
            if str(col).lower() in (
                "estado_caja",
                "estado_cita",
                "estado",
                "estado de la cita",
            ):
                from components.kpi_cards import estado_badge
                celda = estado_badge(celda)
            elif col in monto_cols:
                celda = f'<span class="monto">{celda}</span>'
            align = ' style="text-align:right;"' if col in monto_cols else ""
            html.append(f"<td{align}>{celda}</td>")
        html.append("</tr>")

    html.append("</tbody></table>")
    st.markdown("".join(html), unsafe_allow_html=True)


def estado_badge_html(valor):
    from components.kpi_cards import estado_badge
    return estado_badge(valor)
