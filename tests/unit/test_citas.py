"""Pruebas unitarias para backend/app/services/citas.py"""
from unittest.mock import MagicMock

from app.services.citas import (
    crear_cita,
    cancelar_cita,
    obtener_citas,
    reagendar_cita,
)


def test_crear_cita_devuelve_id_cita(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"id_cita": "cita-123"},          # INSERT cita
        {"total_pagado": 20000},          # SELECT SUM pagos
    ]

    datos = MagicMock(
        id_cotizacion="cot-1",
        fecha_cita="2025-01-15",
        hora_bloque="10:00:00",
        id_tatuador="tat-1",
        id_motivo=None,
        estado_cita="Agendada",
    )
    usuario = {"id_usuario": "tat-1"}
    resultado = crear_cita(conn, datos, usuario)

    assert resultado == {"id_cita": "cita-123"}
    conn.commit.assert_called_once()


def test_crear_cita_actualiza_estado_caja_si_pago_suficiente(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"id_cita": "cita-1"},
        {"total_pagado": 50000},
    ]

    datos = MagicMock(
        id_cotizacion="cot-1", fecha_cita="2025-01-15", hora_bloque="10:00:00",
        id_tatuador="tat-1", id_motivo=None, estado_cita="Agendada",
    )
    crear_cita(conn, datos, {"id_usuario": "tat-1"})

    # Verificar que se ejecutó UPDATE de estado_caja
    calls = cur.execute.call_args_list
    assert any("UPDATE public.cotizaciones" in str(call) for call in calls)


def test_crear_cita_no_actualiza_estado_caja_si_pago_insuficiente(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"id_cita": "cita-1"},
        {"total_pagado": 10000},
    ]

    datos = MagicMock(
        id_cotizacion="cot-1", fecha_cita="2025-01-15", hora_bloque="10:00:00",
        id_tatuador="tat-1", id_motivo=None, estado_cita="Agendada",
    )
    crear_cita(conn, datos, {"id_usuario": "tat-1"})

    calls = cur.execute.call_args_list
    assert not any("UPDATE public.cotizaciones" in str(call) for call in calls)


def test_reagendar_cita_actualiza_estado(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {"id_cita": "cita-1"}

    resultado = reagendar_cita(conn, "cita-1", "2025-01-20", "13:00:00", {"id_usuario": "tat-1"})

    assert resultado == {"id_cita": "cita-1"}
    args = cur.execute.call_args[0][0]
    assert "estado_cita = 'Reagendada'" in args


def test_cancelar_cita_requiere_id_motivo(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {"id_cita": "cita-1"}

    resultado = cancelar_cita(conn, "cita-1", 1, {"id_usuario": "tat-1"})

    assert resultado == {"id_cita": "cita-1"}
    args = cur.execute.call_args[0][0]
    params = cur.execute.call_args[0][1]
    assert "estado_cita = 'Cancelada'" in args
    assert "id_motivo = %s" in args
    assert params == (1, "cita-1")


def test_obtener_citas_dueno_ve_todas(mock_db, usuario_dueno):
    conn, cur = mock_db
    cur.fetchall.return_value = [{"id_cita": "cita-1"}]

    resultado = obtener_citas(conn, usuario_dueno)

    assert len(resultado) == 1
    args = cur.execute.call_args[0][0]
    assert "WHERE c.id_tatuador" not in args


def test_obtener_citas_tatuador_filtra_por_id(mock_db, usuario_tatuador):
    conn, cur = mock_db
    cur.fetchall.return_value = []

    obtener_citas(conn, usuario_tatuador)

    args = cur.execute.call_args[0][0]
    params = cur.execute.call_args[0][1]
    assert "WHERE c.id_tatuador = %s" in args
    assert params == ("22222222-2222-2222-2222-222222222222",)
