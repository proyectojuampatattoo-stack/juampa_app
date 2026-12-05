"""Pruebas unitarias para backend/app/services/pagos.py"""
from unittest.mock import MagicMock

import pytest
from app.services.pagos import registrar_pago


def test_registrar_pago_devuelve_id_pago(mock_db):
    conn, cur = mock_db
    # Primera consulta: estado_caja y monto_cotizado de la cotización
    cur.fetchone.side_effect = [
        {"estado_caja": "Solo cotizando", "monto_cotizado": 50000,
         "total_pagado_previo": 0},  # SELECT cotización
        {"id_pago": "pago-123"},                                        # INSERT pago
        {"total_pagado": 20000},                                        # SELECT SUM pagos
    ]

    datos = MagicMock(id_cotizacion="cot-1", monto=20000, tipo_pago="Abono")
    resultado = registrar_pago(conn, datos, "user-1")

    assert resultado["id_pago"] == "pago-123"
    assert resultado["estado_caja"] == "Abono pendiente"
    conn.commit.assert_called_once()


def test_registrar_pago_abono_insuficiente_raise(mock_db):
    """El validador rechaza abonos menores al mínimo."""
    conn, cur = mock_db

    datos = MagicMock(id_cotizacion="cot-1", monto=5000, tipo_pago="Abono")
    with pytest.raises(ValueError, match="abono mínimo"):
        registrar_pago(conn, datos, "user-1")


def test_registrar_pago_saldo_valido(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"estado_caja": "Abonado/confirmado", "monto_cotizado": 50000,
         "total_pagado_previo": 20000},
        {"id_pago": "pago-saldo"},
        {"total_pagado": 50000},
    ]

    datos = MagicMock(id_cotizacion="cot-1", monto=30000, tipo_pago="Saldo")
    resultado = registrar_pago(conn, datos, "user-1")

    assert resultado["id_pago"] == "pago-saldo"
    assert resultado["estado_caja"] == "Finalizado"


def test_registrar_pago_supera_saldo_raise(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {
        "estado_caja": "Solo cotizando",
        "monto_cotizado": 20000,
        "total_pagado_previo": 0,
    }
    datos = MagicMock(id_cotizacion="cot-1", monto=25000, tipo_pago="Abono")

    with pytest.raises(ValueError, match="no puede superar el saldo"):
        registrar_pago(conn, datos, "user-1")

    assert not any("INSERT INTO public.pagos" in str(call) for call in cur.execute.call_args_list)
    conn.commit.assert_not_called()


def test_registrar_pago_igual_al_saldo_ok(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"estado_caja": "Solo cotizando", "monto_cotizado": 20000,
         "total_pagado_previo": 0},
        {"id_pago": "pago-igual-saldo"},
        {"total_pagado": 20000},
    ]
    datos = MagicMock(id_cotizacion="cot-1", monto=20000, tipo_pago="Abono")

    resultado = registrar_pago(conn, datos, "user-1")

    assert resultado["id_pago"] == "pago-igual-saldo"
    assert resultado["estado_caja"] == "Abono pendiente"
    conn.commit.assert_called_once()
