"""Pruebas unitarias para frontend/streamlit/utils/session.py"""
from unittest.mock import MagicMock, patch


@patch("utils.session.st")
def test_init_session_crea_claves(mock_st, session_state):
    mock_st.session_state = session_state

    from utils.session import init_session
    init_session()

    assert session_state["access_token"] is None
    assert session_state["user"] is None
    assert session_state["page"] == "acceso"


@patch("utils.session.st")
def test_login_guarda_usuario(mock_st, session_state):
    mock_st.session_state = session_state

    from utils.session import login
    login("tok-123", "dueno", nombre="Juan", id_usuario="usr-1")

    assert session_state["access_token"] == "tok-123"
    assert session_state["user"] == {"rol": "dueno", "nombre": "Juan", "id_usuario": "usr-1"}


@patch("utils.session.st")
def test_logout_limpia_sesion(mock_st, session_state):
    session_state["access_token"] = "tok"
    session_state["user"] = {"rol": "dueno"}
    session_state["page"] = "inicio"
    mock_st.session_state = session_state
    mock_st.rerun = MagicMock()

    from utils.session import logout
    logout()

    assert session_state["access_token"] is None
    assert session_state["user"] is None
    assert session_state["page"] == "acceso"
    mock_st.rerun.assert_called_once()


@patch("utils.session.st")
def test_is_dueno(mock_st, session_state):
    mock_st.session_state = session_state

    from utils.session import is_dueno, is_tatuador

    session_state["user"] = {"rol": "dueno"}
    assert is_dueno() is True
    assert is_tatuador() is False

    session_state["user"] = {"rol": "tatuador"}
    assert is_dueno() is False
    assert is_tatuador() is True

    session_state["user"] = None
    assert not is_dueno()
    assert not is_tatuador()
