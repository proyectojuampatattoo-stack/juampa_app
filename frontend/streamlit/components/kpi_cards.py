import streamlit as st


def kpi_card(label, value, trend=None, trend_label=""):
    trend_html = ""
    if trend is not None:
        color = "var(--status-success)" if trend >= 0 else "var(--status-danger)"
        arrow = "▲" if trend >= 0 else "▼"
        trend_html = f'<div class="kpi-trend" style="color:{color};">{arrow} {abs(trend):.1%} {trend_label}</div>'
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
    color_map = {"info": "#58a6ff"}
    bg_map = {"info": "rgba(88, 166, 255, 0.1)"}
    if tipo == "info":
        st.markdown(
            f'<div class="alert alert-info" style="color:{color_map[tipo]};background:{bg_map[tipo]};">'
            f'{message}</div>',
            unsafe_allow_html=True,
        )
        return
    st.markdown(
        f"""
        <div class="alert alert-{tipo}">
            {message}
        </div>
        """,
        unsafe_allow_html=True,
    )


def estado_campo(mensaje, valido):
    color = "var(--status-success)" if valido else "var(--status-warning)"
    fondo = "var(--status-success-bg)" if valido else "var(--status-warning-bg)"
    icono = "✓" if valido else "!"
    st.markdown(
        f'<div role="status" class="estado-campo" style="--ec-color:{color};--ec-bg:{fondo};">'
        f'<span style="color:{color};">{icono}</span>&nbsp;'
        f'<span style="color:var(--text-primary);">{mensaje}</span></div>',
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
    st.markdown(
        f"""
        <div class="page-header">
            <h1 class="page-title">{titulo}</h1>
            <p class="page-subtitle">{subtitulo}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def tarjeta_crm(titulo=None, campos=None, subtitulo=None):
    """Renderiza una tarjeta contenedora estilo CRM con grilla limpia de campos."""
    with st.container(border=True):
        if titulo:
            st.markdown(
                f'<div style="font-size:0.78rem;color:var(--accent-color);text-transform:uppercase;'
                f'font-weight:700;letter-spacing:0.05em;margin-bottom:0.65rem;">{titulo}</div>',
                unsafe_allow_html=True,
            )
        if subtitulo:
            st.markdown(
                f'<div style="font-size:0.8rem;color:var(--text-muted);margin-bottom:0.75rem;">{subtitulo}</div>',
                unsafe_allow_html=True,
            )
        if campos:
            items_html = []
            for etiqueta, valor in campos:
                val_str = "—" if valor is None or str(valor).strip() == "" else str(valor)
                items_html.append(
                    f'<div>'
                    f'<div style="color:var(--text-muted);font-size:0.72rem;text-transform:uppercase;letter-spacing:0.04em;">{etiqueta}</div>'
                    f'<div style="color:var(--text-primary);font-weight:600;margin-top:0.2rem;">{val_str}</div>'
                    f'</div>'
                )
            partes = "".join(items_html)
            st.markdown(
                f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:0.9rem 1.4rem;">{partes}</div>',
                unsafe_allow_html=True,
            )
