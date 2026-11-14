"""Pruebas unitarias para backend/app/services/cotizaciones.py"""
from unittest.mock import MagicMock, patch

from app.services.cotizaciones import (
    crear_cotizacion,
    obtener_cotizaciones,
    obtener_cotizaciones_seguimiento,
    obtener_detalle_cotizacion,
)


def test_crear_cotizacion_devuelve_id(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {"id_cotizacion": "cot-123"}

    datos = MagicMock(
        id_cliente="cli-1",
        id_tatuaje="tat-1",
        id_tatuador="tat-2",
        monto_cotizado=50000,
        estado_caja="Solo cotizando",
        observaciones="Prueba",
        resultado_encuesta=None,
    )
    resultado = crear_cotizacion(conn, datos)

    assert resultado == {"id_cotizacion": "cot-123"}
    conn.commit.assert_called_once()


def test_obtener_cotizaciones_dueno_ve_todas(mock_db, usuario_dueno):
    conn, cur = mock_db
    cur.fetchall.return_value = [{"id_cotizacion": "cot-1"}]

    resultado = obtener_cotizaciones(conn, usuario_dueno)

    assert len(resultado) == 1
    args = cur.execute.call_args[0][0]
    assert "WHERE c.id_tatuador" not in args


def test_obtener_cotizaciones_tatuador_solo_suyas(mock_db, usuario_tatuador):
    conn, cur = mock_db
    cur.fetchall.return_value = []

    obtener_cotizaciones(conn, usuario_tatuador)

    args = cur.execute.call_args[0][0]
    params = cur.execute.call_args[0][1]
    assert "WHERE c.id_tatuador = %s" in args
    assert params == ("22222222-2222-2222-2222-222222222222",)


def test_obtener_cotizaciones_seguimiento(mock_db):
    conn, cur = mock_db
    cur.fetchall.return_value = [{"id_cotizacion": "cot-estancada"}]

    resultado = obtener_cotizaciones_seguimiento(conn)

    assert len(resultado) == 1
    args = cur.execute.call_args[0][0]
    assert "Solo cotizando" in args
    assert "Abono pendiente" in args


def test_obtener_detalle_cotizacion_retorna_estructura_completa(mock_db):
    conn, cur = mock_db

    cur.fetchone.side_effect = [
        {"id_cotizacion": "cot-1", "id_cliente": "cli-1", "id_tatuaje": "tat-1",
         "id_tatuador": "usr-1", "monto_cotizado": 50000, "estado_caja": "Abono pendiente",
         "observaciones": "Prueba", "resultado_encuesta": None, "created_at": None,
         "cliente_id": "cli-1", "cliente_nombre": "Juan", "cliente_apellido": "Perez",
         "telefono": "+56912345678", "correo": "juan@mail.com", "instagram": "@juan",
         "ciudad": "Coquimbo", "medio_contacto": "WhatsApp",
         "tatuaje_id": "tat-1", "estilo": "Tradicional", "categoria": "Color",
         "zona_cuerpo": "Brazo", "tamano": "Mediano (5-15cm)",
         "tatuador_id": "usr-1", "tatuador_nombre": "Tatuadora"},
        None,  # pagos
        None,  # citas
        None,  # seguimientos
    ]
    cur.fetchall.side_effect = [[], [], []]

    with patch("app.services.cotizaciones.get_db_connection", return_value=conn):
        resultado = obtener_detalle_cotizacion("cot-1")

    assert resultado is not None
    assert resultado["cotizacion"]["id_cotizacion"] == "cot-1"
    assert resultado["cliente"]["nombre"] == "Juan"
    assert resultado["pagos"] == []
    assert resultado["citas"] == []
    assert resultado["seguimientos"] == []


def test_obtener_detalle_cotizacion_no_existente_retorna_none(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = None

    with patch("app.services.cotizaciones.get_db_connection", return_value=conn):
        resultado = obtener_detalle_cotizacion("cot-inexistente")

    assert resultado is None
