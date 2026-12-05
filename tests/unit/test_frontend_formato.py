"""Pruebas unitarias para frontend/streamlit/utils/formato.py"""
from utils.formato import (
    a_hora_chile,
    clp,
    pct,
    fecha_larga,
    hora_corta,
    telefono_valido,
    correo_valido,
    monto_cotizado_valido,
)


def test_a_hora_chile_convierte_utc_a_horario_de_chile():
    assert a_hora_chile("2026-12-05 16:40:00+00:00") == "2026-12-05 13:40"


def test_a_hora_chile_convierte_fecha_al_dia_anterior():
    assert a_hora_chile("2026-12-05 02:00:00+00:00") == "2026-12-04 23:00"


def test_a_hora_chile_none():
    assert a_hora_chile(None) == "—"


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


def test_telefono_valido_sigue_la_regla_existente():
    assert telefono_valido("+56912345678") is True
    assert telefono_valido("12345678") is True
    assert telefono_valido("+56 912345678") is False
    assert telefono_valido("123") is False


def test_correo_valido_sigue_la_regla_existente():
    assert correo_valido("juan.perez@gmail.com") is True
    assert correo_valido("usuario@dominio.cl") is True
    assert correo_valido("juanperez.gmail.com") is False
    assert correo_valido("juan @gmail.com") is False


def test_monto_cotizado_respeta_minimo_e_incrementos():
    assert monto_cotizado_valido(20000) is True
    assert monto_cotizado_valido(25000) is True
    assert monto_cotizado_valido(50000) is True
    assert monto_cotizado_valido(19999) is False
    assert monto_cotizado_valido(21000) is False
