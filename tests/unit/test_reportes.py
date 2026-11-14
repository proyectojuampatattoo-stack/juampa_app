"""Pruebas unitarias para backend/app/services/reportes.py"""
from datetime import date
from unittest.mock import MagicMock

from app.services.reportes import obtener_reporte_mensual


def test_obtener_reporte_mensual_retorna_totales(mock_db, usuario_dueno):
    conn, cur = mock_db
    cur.fetchall.return_value = [{"id_cotizacion": "cot-1", "total_pagado": 20000, "saldo_pendiente": 30000}]
    cur.fetchone.return_value = {"total_cotizado": 50000, "total_pagado": 20000}

    resultado = obtener_reporte_mensual(conn, date(2025, 1, 1), date(2025, 1, 31), usuario_dueno)

    assert len(resultado["cotizaciones"]) == 1
    assert resultado["total_cotizado"] == 50000
    assert resultado["total_pagado"] == 20000
