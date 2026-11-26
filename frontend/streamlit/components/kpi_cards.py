import streamlit as st


def kpi_card(label, value, trend=None, trend_label=""):
    trend_html = ""
    if trend is not None:
        color = "#00d084" if trend >= 0 else "#ff4757"
        arrow = "▲" if trend >= 0 else "▼"
        trend_html = f'<div class="kpi-trend">{arrow} {abs(trend):.1%} {trend_label}</div>'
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
        f'<div class="panel-title" style="color:#f3f6fa;font-size:1rem;font-weight:700;'
        f'letter-spacing:0.02em;margin-top:0.25rem;margin-bottom:0.5rem;">{title}</div>',
        unsafe_allow_html=True,
    )


def alert(message, tipo="error"):
    color_map = {"error": "#e50914", "success": "#00d084", "warning": "#ff9f43"}
    bg_map = {"error": "rgba(229, 9, 20, 0.1)", "success": "rgba(0, 208, 132, 0.1)", "warning": "rgba(255, 159, 67, 0.1)"}
    st.markdown(
        f"""
        <div class="alert alert-{tipo}" style="background-color: {bg_map[tipo]}; border-color: {color_map[tipo]}; color: {color_map[tipo]};">
            {message}
        </div>
        """,
        unsafe_allow_html=True,
    )


def estado_campo(mensaje, valido):
    color = "#00d084" if valido else "#ff9f43"
    fondo = "rgba(0, 208, 132, 0.12)" if valido else "rgba(255, 159, 67, 0.12)"
    icono = "✓" if valido else "!"
    st.markdown(
        f'<div role="status" style="margin-top:-0.35rem;margin-bottom:0.75rem;'
        f'padding:0.5rem 0.7rem;border:1px solid {color};border-radius:8px;'
        f'background:{fondo};font-size:0.8125rem;font-weight:600;line-height:1.4;">'
        f'<span style="color:{color};">{icono}</span>&nbsp;'
        f'<span style="color:#f3f6fa;">{mensaje}</span></div>',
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
            {f'<div style="font-size:0.7rem;color:#a1a1aa;margin-top:0.25rem;">{subtitulo}</div>' if subtitulo else ''}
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
    partes = []
    if titulo:
        partes.append(
            f'<div style="font-size:0.78rem;color:#93c5fd;text-transform:uppercase;'
            f'font-weight:700;letter-spacing:0.05em;margin-bottom:0.65rem;">{titulo}</div>'
        )
    if subtitulo:
        partes.append(
            f'<div style="font-size:0.8rem;color:#a1a1aa;margin-bottom:0.75rem;">{subtitulo}</div>'
        )
    if campos:
        items_html = []
        for etiqueta, valor in campos:
            val_str = "—" if valor is None or str(valor).strip() == "" else str(valor)
            items_html.append(
                f'<div>'
                f'<div style="color:#a1a1aa;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.04em;">{etiqueta}</div>'
                f'<div style="color:#ffffff;font-weight:600;margin-top:0.2rem;">{val_str}</div>'
                f'</div>'
            )
        partes.append(
            f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:0.9rem 1.4rem;">'
            f'{"".join(items_html)}</div>'
        )
    cuerpo = "".join(partes)
    st.markdown(
        f'<div style="background:#111827;border:1px solid rgba(255,255,255,0.08);'
        f'border-radius:10px;padding:1.2rem 1.45rem;margin-bottom:0.65rem;">{cuerpo}</div>',
        unsafe_allow_html=True,
    )
