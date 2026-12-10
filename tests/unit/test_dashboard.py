"""Pruebas unitarias para backend/app/services/dashboard.py"""
from unittest.mock import MagicMock

from app.services.dashboard import (
    obtener_embudo,
    obtener_kpis,
    obtener_proximas_sesiones,
    obtener_seguimientos,
)


def test_obtener_kpis_retorna_diccionario(mock_db, usuario_dueno):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {
            "total_cotizado": 100000,
            "total_pagado": 60000,
            "cuentas_por_cobrar": 40000,
            "tasa_reserva": 0.5,
            "tasa_reactivacion": 0.3,
        },
        {"reagendamientos": 2},
    ]

    resultado = obtener_kpis(conn, usuario_dueno)

    assert resultado["total_cotizado"] == 100000
    assert resultado["reagendamientos"] == 2


def test_obtener_embudo_agrupa_por_estado(mock_db, usuario_dueno):
    conn, cur = mock_db
    cur.fetchall.return_value = [
        {"estado_caja": "Solo cotizando", "cantidad": 5},
        {"estado_caja": "Abono pendiente", "cantidad": 3},
    ]

    resultado = obtener_embudo(conn, usuario_dueno)

    assert len(resultado) == 2
    assert resultado[0]["estado_caja"] == "Solo cotizando"


def test_obtener_proximas_sesiones_dueno_sin_filtro(mock_db, usuario_dueno):
    conn, cur = mock_db
    cur.fetchall.return_value = [{"id_cita": "cita-1"}]

    resultado = obtener_proximas_sesiones(conn, usuario_dueno)

    assert len(resultado) == 1
    args = cur.execute.call_args[0][0]
    assert "AND c.id_tatuador" not in args


def test_obtener_proximas_sesiones_tatuador_con_filtro(mock_db, usuario_tatuador):
    conn, cur = mock_db
    cur.fetchall.return_value = []

    obtener_proximas_sesiones(conn, usuario_tatuador)

    args = cur.execute.call_args[0][0]
    params = cur.execute.call_args[0][1]
    assert "AND c.id_tatuador = %s" in args
    assert params == ("22222222-2222-2222-2222-222222222222",)


def test_obtener_seguimientos_retorna_tres_claves(mock_db, usuario_tatuador):
    conn, cur = mock_db
    cur.fetchall.side_effect = [[], [], []]

    resultado = obtener_seguimientos(conn, usuario_tatuador)

    assert set(resultado.keys()) == {"cotizaciones_sin_abono", "recordatorios_manana", "encuestas_pendientes"}


def test_obtener_seguimientos_filtra_recordatorios_por_fecha_de_cita(
    mock_db, usuario_tatuador
):
    conn, cur = mock_db
    cur.fetchall.side_effect = [[], [], []]

    obtener_seguimientos(conn, usuario_tatuador)

    sql_recordatorios = cur.execute.call_args_list[1][0][0]
    assert "ci.fecha_cita = CURRENT_DATE + 1" in sql_recordatorios
    assert "JOIN public.citas ci" in sql_recordatorios
    assert "LEFT JOIN public.citas ci" not in sql_recordatorios
    assert "fecha_generacion::date = CURRENT_DATE + 1" not in sql_recordatorios


def test_recordatorios_manana_incluye_responsable_nombre(mock_db, usuario_dueno):
    conn, cur = mock_db
    cur.fetchall.side_effect = [[], [], []]

    obtener_seguimientos(conn, usuario_dueno)

    sql_recordatorios = cur.execute.call_args_list[1][0][0]
    assert "responsable_nombre" in sql_recordatorios
    assert "LEFT JOIN public.usuarios u ON u.id_usuario = ci.id_tatuador" in sql_recordatorios
