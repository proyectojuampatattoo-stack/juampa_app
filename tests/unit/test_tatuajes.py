"""Pruebas unitarias para backend/app/services/tatuajes.py"""
from unittest.mock import MagicMock

from app.services.tatuajes import crear_tatuaje


def test_crear_tatuaje_devuelve_id_tatuaje(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {"id_tatuaje": "tat-123"}

    datos = MagicMock(
        estilo="Tradicional", categoria="Color", zona_cuerpo="Brazo", tamano="Mediano (5-15cm)"
    )
    resultado = crear_tatuaje(conn, datos)

    assert resultado == {"id_tatuaje": "tat-123"}
    cur.execute.assert_called()
    conn.commit.assert_called_once()
