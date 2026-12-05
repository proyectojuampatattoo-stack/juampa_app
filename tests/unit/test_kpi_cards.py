import pytest
import streamlit as st

from components.kpi_cards import alert


@pytest.mark.parametrize("tipo", ["info", "error", "success", "warning"])
def test_alert_renderiza_mensaje_para_todos_los_tipos(tipo):
    st.markdown.reset_mock()

    alert("mensaje", tipo)

    st.markdown.assert_called_once()
    html = st.markdown.call_args.args[0]
    assert f"alert-{tipo}" in html
    assert "mensaje" in html