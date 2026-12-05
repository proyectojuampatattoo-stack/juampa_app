import streamlit as st


def kpi_card(label, value, trend=None, trend_label=""):
    trend_html = ""
    if trend is not None:
        trend_class = "positive" if trend >= 0 else "negative"
        arrow = "▲" if trend >= 0 else "▼"
        trend_html = (
            f'<div class="kpi-trend {trend_class}">'
            f'{arrow} {abs(trend):.1%} {trend_label}</div>'
        )
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            {trend_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def panel_title(title):
    st.markdown(
        f'<div class="panel-title">{title}</div>',
        unsafe_allow_html=True,
    )


def alert(message, tipo="error"):
    st.markdown(
        f"""
        <div class="alert alert-{tipo}">
            {message}
        </div>
        """,
        unsafe_allow_html=True,
    )


def estado_campo(mensaje, valido):
    color = "var(--ui-status-success)" if valido else "var(--ui-status-warning)"
    fondo = "rgba(0, 208, 132, 0.12)" if valido else "rgba(255, 159, 67, 0.12)"
    icono = "✓" if valido else "!"
    st.markdown(
        f'<div role="status" class="estado-campo" style="--ec-color:{color};--ec-bg:{fondo};">'
        f'<span style="color:{color};">{icono}</span>&nbsp;'
        f'<span class="estado-campo-text">{mensaje}</span></div>',
        unsafe_allow_html=True,
    )


def estado_badge(valor):
    """Devuelve un badge HTML con el color según el estado de la cotización."""
    mapa = {
        "Solo cotizando": "badge-solo-cotizando",
        "Abono pendiente": "badge-abono-pendiente",
        "Abonado/confirmado": "badge-abonado-confirmado",
        "Cancelado": "badge-cancelado",
        "Finalizado": "badge-finalizado",
        "Agendada": "badge-agendada",
        "Reagendada": "badge-reagendada",
        "Cancelada": "badge-cancelada",
        "Atendida": "badge-atendida",
    }
    clase = mapa.get(valor, "badge-solo-cotizando")
    return f'<span class="badge {clase}">{valor}</span>'


def metrica_card(titulo, valor, subtitulo=""):
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{titulo}</div>
            <div class="kpi-value">{valor}</div>
            {f'<div class="kpi-sub">{subtitulo}</div>' if subtitulo else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )


def pagina_header(titulo, subtitulo=""):
    subtitulo_html = (
        f'<p class="page-subtitle">{subtitulo}</p>' if subtitulo else ""
    )
    st.markdown(
        f"""
        <div class="page-header">
            <h1 class="page-title">{titulo}</h1>
            {subtitulo_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def tarjeta_crm(titulo=None, campos=None, subtitulo=None):
    """Renderiza una tarjeta contenedora estilo CRM con grilla limpia de campos."""
    with st.container(border=True):
        if titulo:
            st.markdown(
                f'<div class="crm-card-title">{titulo}</div>',
                unsafe_allow_html=True,
            )
        if subtitulo:
            st.markdown(
                f'<div class="crm-card-subtitle">{subtitulo}</div>',
                unsafe_allow_html=True,
            )
        if campos:
            items_html = []
            for etiqueta, valor in campos:
                val_str = "—" if valor is None or str(valor).strip() == "" else str(valor)
                items_html.append(
                    f'<div>'
                    f'<div class="crm-card-field-label">{etiqueta}</div>'
                    f'<div class="crm-card-field-value">{val_str}</div>'
                    f'</div>'
                )
            partes = "".join(items_html)
            st.markdown(
                f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:0.9rem 1.4rem;">{partes}</div>',
                unsafe_allow_html=True,
            )
