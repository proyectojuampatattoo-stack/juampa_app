"""Pruebas para frontend/streamlit/utils/vencimiento.py"""
from contextlib import contextmanager
from unittest.mock import MagicMock

import pytest

from utils.vencimiento import ejecutar_vencimiento_si_corresponde


class _Session(dict):
    """Dict con acceso por atributo para simular st.session_state."""
    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError:
            raise AttributeError(name)

    def __setattr__(self, name, value):
        self[name] = value


def _make_get_db(res):
    """Crea una función get_db que devuelve un context manager simulado."""
    conn = MagicMock()
    cur = MagicMock()
    cur.fetchall.return_value = [{"id_cotizacion": f"c-{i}"} for i in range(res)]
    conn.cursor.return_value.__enter__.return_value = cur
    conn.cursor.return_value.__exit__.return_value = False

    @contextmanager
    def _get_db():
        yield conn

    return _get_db


def test_tatuador_no_ejecuta_nada():
    session = _Session()
    session["_vencimiento_ejecutado"] = False
    user = {"rol": "tatuador", "id_usuario": "tat-1"}

    n = ejecutar_vencimiento_si_corresponde(session, _make_get_db(3), user)

    assert n == 0
    assert session.get("_vencimiento_ejecutado") is False


def test_dueno_ejecuta_una_sola_vez_por_sesion():
    session = _Session()
    session["_vencimiento_ejecutado"] = False
    user = {"rol": "dueno", "id_usuario": "dueno-1"}

    get_db = _make_get_db(2)

    n1 = ejecutar_vencimiento_si_corresponde(session, get_db, user)
    n2 = ejecutar_vencimiento_si_corresponde(session, get_db, user)

    assert n1 == 2
    assert n2 == 0
    assert session["_vencimiento_ejecutado"] is True


def test_si_el_servicio_lanza_excepcion_no_se_rompe_y_no_se_repite():
    session = _Session()
    session["_vencimiento_ejecutado"] = False
    user = {"rol": "dueno", "id_usuario": "dueno-1"}

    def _get_db_que_falla():
        raise Exception("Error de conexión a BD")

    n1 = ejecutar_vencimiento_si_corresponde(session, _get_db_que_falla, user)
    n2 = ejecutar_vencimiento_si_corresponde(session, _get_db_que_falla, user)

    assert n1 == 0
    assert n2 == 0
    assert session["_vencimiento_ejecutado"] is True
