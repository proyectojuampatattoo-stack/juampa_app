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
        "nombre": "Juan", "apellido": "Perez", "telefono": 56912345678,
        "correo": "juan@mail.com", "instagram": float("nan"),
        "sexo": float("nan"), "edad": 32.0, "ciudad": float("nan"),
        "medio_contacto": float("nan"),
    }.get(k, d)

    fila_invalida = MagicMock()
    fila_invalida.get.side_effect = lambda k, d=None: {
        "nombre": "Juan", "apellido": "Perez", "telefono": None,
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
    llamadas = cur.execute.call_args_list
    consulta_cliente = next(
        llamada for llamada in llamadas
        if llamada.args[0].startswith("SELECT id_cliente")
    )
    insercion_cliente = next(
        llamada for llamada in llamadas
        if "INSERT INTO public.clientes" in llamada.args[0]
    )
    assert consulta_cliente.args[1] == ("56912345678",)
    assert insercion_cliente.args[1][2] == "56912345678"
    assert insercion_cliente.args[1][4:9] == (None, None, 32, None, None)
    conn.commit.assert_called_once()


def test_cargar_planilla_continua_despues_de_error_en_una_fila(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [None, {"id_cliente": "cliente-2"}]

    def crear_fila(telefono):
        fila = MagicMock()
        fila.get.side_effect = lambda k, d=None: {
            "nombre": "Juan", "apellido": "Perez", "telefono": telefono,
            "correo": "juan@mail.com", "instagram": None, "sexo": None,
            "edad": None, "ciudad": None, "medio_contacto": None,
        }.get(k, d)
        return fila

    def ejecutar(sql, parametros=None):
        if sql.startswith("SELECT id_cliente") and parametros == ("56911111111",):
            raise RuntimeError("error simulado")

    cur.execute.side_effect = ejecutar
    df_mock = MagicMock()
    df_mock.__len__.return_value = 2
    df_mock.iterrows.return_value = [
        (0, crear_fila(56911111111)),
        (1, crear_fila(56922222222)),
    ]

    with patch("app.services.planilla.pd.read_excel", return_value=df_mock):
        with patch("app.services.planilla.get_db_connection", return_value=conn):
            resultado = cargar_planilla(b"contenido", "user-1")

    assert resultado["guardadas"] == 1
    assert resultado["errores"] == 1
    assert "error simulado" in resultado["detalle_errores"][0]
    sql_ejecutado = [llamada.args[0] for llamada in cur.execute.call_args_list]
    assert "ROLLBACK TO SAVEPOINT cargar_planilla_fila" in sql_ejecutado
    assert sql_ejecutado.count("RELEASE SAVEPOINT cargar_planilla_fila") == 2
    conn.commit.assert_called_once()
