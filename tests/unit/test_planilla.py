"""Pruebas unitarias para backend/app/services/planilla.py"""
from unittest.mock import MagicMock, patch

from app.services.planilla import cargar_planilla


def test_cargar_planilla_archivo_invalido_retorna_error():
    with patch("app.services.planilla.pd.read_excel", side_effect=Exception("no es excel")):
        resultado = cargar_planilla(b"no es excel", "user-1")

    assert resultado["guardadas"] == 0
    assert resultado["errores"] == 1
    assert len(resultado["detalle_errores"]) == 1


def test_cargar_planilla_filas_sin_campos_obligatorios(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [None, {"id_cliente": "cliente-1"}]

    fila_valida = MagicMock()
    fila_valida.get.side_effect = lambda k, d=None: {
        "nombre": "Juan", "apellido": "Perez", "telefono": "+56912345678",
        "correo": "juan@mail.com", "instagram": None, "sexo": None,
        "edad": None, "ciudad": None, "medio_contacto": None,
    }.get(k, d)

    fila_invalida = MagicMock()
    fila_invalida.get.side_effect = lambda k, d=None: {
        "nombre": "", "apellido": "Perez", "telefono": "+56912345678",
        "correo": "juan@mail.com", "instagram": None, "sexo": None,
        "edad": None, "ciudad": None, "medio_contacto": None,
    }.get(k, d)

    df_mock = MagicMock()
    df_mock.__len__.return_value = 2
    df_mock.iterrows.return_value = [(0, fila_valida), (1, fila_invalida)]

    with patch("app.services.planilla.pd.read_excel", return_value=df_mock):
        with patch("app.services.planilla.get_db_connection", return_value=conn):
            resultado = cargar_planilla(b"contenido", "user-1")

    assert resultado["guardadas"] == 1
    assert resultado["errores"] == 1
    assert "faltan campos obligatorios" in resultado["detalle_errores"][0]
    conn.commit.assert_called_once()
