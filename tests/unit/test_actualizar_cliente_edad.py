"""Pruebas para actualizar_cliente con validación de mayoría de edad."""
from datetime import date
from types import SimpleNamespace

from unittest.mock import MagicMock

import pytest

from app.services.clientes import actualizar_cliente


def _datos(fecha_nacimiento, autorizacion_tutor, edad=17):
    return SimpleNamespace(
        nombre="Juan", apellido="Perez", telefono="+56912345678", correo="juan@mail.com",
        instagram="@juan", sexo="Hombre", edad=edad, ciudad="Coquimbo",
        medio_contacto="WhatsApp", fecha_nacimiento=fecha_nacimiento,
        autorizacion_tutor=autorizacion_tutor,
    )


def test_actualizar_cliente_menor_sin_autorizacion_lanza_valueerror(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {"id_cliente": "cli-1"}
    with pytest.raises(ValueError, match="18 años"):
        actualizar_cliente(conn, "cli-1", _datos(date(2010, 1, 1), False), "user-1")
    cur.execute.assert_not_called()


def test_actualizar_cliente_menor_con_autorizacion_ejecuta_update(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {"id_cliente": "cli-1"}
    actualizar_cliente(conn, "cli-1", _datos(date(2010, 1, 1), True), "user-1")
    args = cur.execute.call_args[0][0]
    assert "COALESCE" in args
    assert "fecha_nacimiento" in args
    assert "autorizacion_tutor" in args
    conn.commit.assert_called_once()


def test_actualizar_cliente_sin_fecha_nacimiento_no_valida(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {"id_cliente": "cli-1"}
    datos = SimpleNamespace(
        nombre="Juan", apellido="Perez", telefono="+56912345678", correo="juan@mail.com",
        instagram="@juan", sexo="Hombre", edad=25, ciudad="Coquimbo",
        medio_contacto="WhatsApp",
    )
    # No tiene fecha_nacimiento, así que no valida mayoría de edad
    actualizar_cliente(conn, "cli-1", datos, "user-1")
    args = cur.execute.call_args[0][0]
    assert "COALESCE" in args
    conn.commit.assert_called_once()
