"""Pruebas para cotizaciones vencidas (solo dueño)."""
from app.services.cotizaciones import (
    obtener_cotizaciones_vencidas,
    vencer_cotizaciones,
    DIAS_VENCIMIENTO,
)


def test_tatuador_no_puede_consultar_vencidas(mock_db, usuario_tatuador):
    conn, _ = mock_db
    try:
        obtener_cotizaciones_vencidas(conn, usuario_tatuador)
    except ValueError:
        pass
    else:
        raise AssertionError("Se esperaba ValueError para tatuador")


def test_tatuador_no_puede_vencer_cotizaciones(mock_db, usuario_tatuador):
    conn, _ = mock_db
    try:
        vencer_cotizaciones(conn, usuario_tatuador)
    except ValueError:
        pass
    else:
        raise AssertionError("Se esperaba ValueError para tatuador")


def test_sql_contiene_not_exist_y_parametro_dias(mock_db, usuario_dueno):
    conn, cur = mock_db
    obtener_cotizaciones_vencidas(conn, usuario_dueno)
    sql = cur.execute.call_args[0][0]
    params = cur.execute.call_args[0][1]
    assert "NOT EXISTS" in sql
    assert "public.pagos" in sql
    assert params == (DIAS_VENCIMIENTO,)


def test_vencer_cotizaciones_devuelve_vencidas_y_commit(mock_db, usuario_dueno):
    conn, cur = mock_db
    cur.fetchall.return_value = [
        {"id_cotizacion": "aaa"},
        {"id_cotizacion": "bbb"},
    ]
    res = vencer_cotizaciones(conn, usuario_dueno)
    assert res == {"vencidas": 2}
    conn.commit.assert_called_once()
