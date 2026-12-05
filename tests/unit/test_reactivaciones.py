"""Pruebas unitarias para backend/app/services/reactivaciones.py"""
from unittest.mock import MagicMock

from app.services.reactivaciones import crear_reactivacion, generar_pendientes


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


def test_generar_pendientes_crea_tres_tipos_sin_duplicar(mock_db, usuario_dueno):
    conn, cur = mock_db

    resultado = generar_pendientes(conn, usuario_dueno)

    assert cur.execute.call_count == 3
    conn.commit.assert_called_once()
    assert resultado == {"generado": True}

    tipos = (
        "Reactivacion Cotizacion",
        "Recordatorio Dia Previo",
        "Encuesta Satisfaccion",
    )
    consultas = [llamada[0][0] for llamada in cur.execute.call_args_list]
    for sql, tipo in zip(consultas, tipos):
        assert tipo in sql
        assert "NOT EXISTS" in sql

    assert "r.fecha_confirmado_envio IS NULL" in consultas[0]
    assert "r.fecha_confirmado_envio >= CURRENT_TIMESTAMP - INTERVAL '3 days'" in consultas[0]
    assert "r.fecha_generacion::date = CURRENT_DATE" in consultas[1]
    assert "ci.fecha_cita BETWEEN CURRENT_DATE - 7 AND CURRENT_DATE" in consultas[2]
