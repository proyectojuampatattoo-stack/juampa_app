"""Pruebas unitarias para backend/app/services/pagos.py"""
from unittest.mock import MagicMock

import pytest
from app.services.pagos import registrar_pago


def test_registrar_pago_devuelve_id_pago(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {"id_pago": "pago-123"}

    datos = MagicMock(id_cotizacion="cot-1", monto=20000, tipo_pago="Abono")
    resultado = registrar_pago(conn, datos, "user-1")

    assert resultado == {"id_pago": "pago-123"}
    cur.execute.assert_called()
    conn.commit.assert_called_once()


def test_registrar_pago_abono_minimo(mock_db):
    """El servicio no valida el monto mínimo; la DB lo hace via CHECK."""
    conn, cur = mock_db
    cur.fetchone.return_value = {"id_pago": "pago-456"}

    datos = MagicMock(id_cotizacion="cot-1", monto=5000, tipo_pago="Abono")
    resultado = registrar_pago(conn, datos, "user-1")

    assert resultado == {"id_pago": "pago-456"}
