"""Pruebas unitarias para backend/app/services/reactivaciones.py"""
from unittest.mock import MagicMock

from app.services.reactivaciones import crear_reactivacion


def test_crear_reactivacion_devuelve_id(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {"id_reactivacion": "rea-123"}

    datos = MagicMock(
        id_cotizacion="cot-1",
        tipo_mensaje="Reactivacion Cotizacion",
        fecha_confirmado_envio=None,
        id_usuario_confirma="usr-1",
        id_motivo_cierre=None,
    )
    resultado = crear_reactivacion(conn, datos)

    assert resultado == {"id_reactivacion": "rea-123"}
    conn.commit.assert_called_once()
