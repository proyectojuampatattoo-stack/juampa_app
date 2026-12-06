"""Pruebas unitarias para backend/app/services/clientes.py"""
from unittest.mock import MagicMock

from app.services.clientes import (
    actualizar_cliente,
    crear_cliente,
    obtener_clientes,
)


def test_crear_cliente_devuelve_id_cliente(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {"id_cliente": "cli-123"}

    datos = MagicMock(
        nombre="Juan", apellido="Perez", telefono="+56912345678", correo="juan@mail.com",
        instagram="@juan", sexo="Hombre", edad=25, ciudad="Coquimbo", medio_contacto="WhatsApp",
    )
    resultado = crear_cliente(conn, datos, "user-1")

    assert resultado == {"id_cliente": "cli-123"}
    conn.commit.assert_called_once()


def test_obtener_clientes_dueno_sin_filtro(mock_db, usuario_dueno):
    conn, cur = mock_db
    cur.fetchall.return_value = [{"id_cliente": "cli-1"}]

    resultado = obtener_clientes(conn, usuario_dueno)

    assert len(resultado) == 1
    args = cur.execute.call_args[0][0]
    assert "WHERE id_usuario_creador" not in args


def test_obtener_clientes_tatuador_filtra_por_creador_o_cotizaciones(mock_db, usuario_tatuador):
    conn, cur = mock_db
    cur.fetchall.return_value = []

    obtener_clientes(conn, usuario_tatuador)

    args = cur.execute.call_args[0][0]
    params = cur.execute.call_args[0][1]
    assert "WHERE c.id_usuario_creador = %s" in args
    assert "EXISTS" in args
    assert "cot.id_tatuador = %s" in args
    assert params == (
        "22222222-2222-2222-2222-222222222222",
        "22222222-2222-2222-2222-222222222222",
    )


def test_actualizar_cliente_usa_coalesce(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {"id_cliente": "cli-1"}

    datos = MagicMock(
        nombre="Juan", apellido="Perez", telefono="+56912345678", correo="juan@mail.com",
        instagram="@juan", sexo="Hombre", edad=25, ciudad="Coquimbo", medio_contacto="WhatsApp",
    )
    actualizar_cliente(conn, "cli-1", datos, "user-1")

    args = cur.execute.call_args[0][0]
    assert "COALESCE" in args
    conn.commit.assert_called_once()
