"""Pruebas unitarias para frontend/streamlit/utils/formato.py"""
from utils.formato import clp, pct, fecha_larga, hora_corta


def test_clp_formato_miles():
    assert clp(1340000) == "$1.340.000"
    assert clp(5000) == "$5.000"
    assert clp(0) == "$0"


def test_clp_valor_none():
    assert clp(None) == "$0"


def test_clp_redondeo():
    assert clp(1234.56) == "$1.235"


def test_pct_formato():
    assert pct(0.667) == "66,7%"
    assert pct(0) == "0,0%"
    assert pct(1) == "100,0%"


def test_pct_valor_none():
    assert pct(None) == "0,0%"


def test_hora_corta():
    assert hora_corta("13:00:00") == "13:00"
    assert hora_corta("10:00:00") == "10:00"
