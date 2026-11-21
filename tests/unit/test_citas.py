"""Pruebas unitarias para backend/app/services/citas.py"""
from unittest.mock import MagicMock

import pytest

from app.services.citas import (
    crear_cita,
    cancelar_cita,
    obtener_citas,
    obtener_bloques_libres,
    reagendar_cita,
    marcar_atendida,
)


def test_crear_cita_devuelve_id_cita(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"disponible": True},           # fn_bloque_disponible
        None,                           # no hay cita activa previa
        {"total_pagado": 20000},        # total pagado antes del INSERT
        {"id_cita": "cita-123"},        # INSERT cita
        {"total_pagado": 20000, "estado_caja": "Solo cotizando", "monto_cotizado": 50000},  # estado_caja
    ]

    datos = MagicMock(
        id_cotizacion="cot-1",
        fecha_cita="2025-01-15",
        hora_bloque="10:00:00",
        id_tatuador="tat-1",
        id_motivo=None,
        estado_cita="Agendada",
    )
    usuario = {"id_usuario": "tat-1", "rol": "tatuador"}
    resultado = crear_cita(conn, datos, usuario)

    assert resultado == {"id_cita": "cita-123"}
    conn.commit.assert_called_once()


def test_crear_cita_bloque_no_disponible_raise(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {"disponible": False}

    datos = MagicMock(
        id_cotizacion="cot-1",
        fecha_cita="2025-01-15",
        hora_bloque="10:00:00",
        id_tatuador="tat-1",
        id_motivo=None,
        estado_cita="Agendada",
    )
    usuario = {"id_usuario": "tat-1", "rol": "tatuador"}

    from app.services.citas import crear_cita as cc
    with pytest.raises(ValueError, match="ya está ocupado"):
        cc(conn, datos, usuario)


def test_crear_cita_cotizacion_ya_tiene_cita_activa_raise(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"disponible": True},           # fn_bloque_disponible
        {"existe": 1},                  # ya hay una cita activa
    ]

    datos = MagicMock(
        id_cotizacion="cot-1",
        fecha_cita="2025-01-15",
        hora_bloque="10:00:00",
        id_tatuador="tat-1",
        id_motivo=None,
        estado_cita="Agendada",
    )
    usuario = {"id_usuario": "tat-1", "rol": "tatuador"}

    with pytest.raises(
        ValueError, match="Esta cotización ya tiene una cita activa. Usa Reagendar."
    ):
        crear_cita(conn, datos, usuario)

    calls = cur.execute.call_args_list
    assert not any("INSERT INTO public.citas" in str(call) for call in calls)
    conn.commit.assert_not_called()


def test_crear_cita_abono_insuficiente_raise(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"disponible": True},           # fn_bloque_disponible
        None,                           # no hay cita activa previa
        {"total_pagado": 10000},        # total pagado antes del INSERT (< 20000)
    ]

    datos = MagicMock(
        id_cotizacion="cot-1",
        fecha_cita="2025-01-15",
        hora_bloque="10:00:00",
        id_tatuador="tat-1",
        id_motivo=None,
        estado_cita="Agendada",
    )
    usuario = {"id_usuario": "tat-1", "rol": "tatuador"}

    with pytest.raises(
        ValueError, match="El abono mínimo para confirmar la cita es \\$20.000\\."
    ):
        crear_cita(conn, datos, usuario)

    calls = cur.execute.call_args_list
    assert not any("INSERT INTO public.citas" in str(call) for call in calls)
    conn.commit.assert_not_called()


def test_crear_cita_actualiza_estado_caja_si_pago_suficiente(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"disponible": True},
        None,
        {"total_pagado": 50000},
        {"id_cita": "cita-1"},
        {"total_pagado": 50000, "estado_caja": "Solo cotizando", "monto_cotizado": 50000},
    ]

    datos = MagicMock(
        id_cotizacion="cot-1", fecha_cita="2025-01-15", hora_bloque="10:00:00",
        id_tatuador="tat-1", id_motivo=None, estado_cita="Agendada",
    )
    crear_cita(conn, datos, {"id_usuario": "tat-1", "rol": "tatuador"})

    calls = cur.execute.call_args_list
    assert any("UPDATE public.cotizaciones" in str(call) for call in calls)
    assert any("estado_caja = 'Abonado/confirmado'" in str(call) for call in calls)


def test_crear_cita_desde_abono_pendiente_pasa_a_abonado_confirmado(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"disponible": True},
        None,
        {"total_pagado": 30000},
        {"id_cita": "cita-1"},
        {"total_pagado": 30000, "estado_caja": "Abono pendiente", "monto_cotizado": 50000},
    ]

    datos = MagicMock(
        id_cotizacion="cot-1", fecha_cita="2025-01-15", hora_bloque="10:00:00",
        id_tatuador="tat-1", id_motivo=None, estado_cita="Agendada",
    )
    crear_cita(conn, datos, {"id_usuario": "tat-1", "rol": "tatuador"})

    calls = cur.execute.call_args_list
    assert any("estado_caja = 'Abonado/confirmado'" in str(call) for call in calls)
    assert not any("estado_caja = 'Abono pendiente'" in str(call) for call in calls)


def test_reagendar_cita_actualiza_estado(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"id_cita": "cita-1", "id_cotizacion": "cot-1", "id_tatuador": "tat-1",
         "estado_cita": "Agendada", "cot_tatuador": "tat-1"},
        {"id_cita": "cita-nueva"},
        {"total_pagado": 50000, "estado_caja": "Abono pendiente", "monto_cotizado": 50000},
    ]
    cur.fetchall.return_value = [{"id_cita": "cita-1"}]

    resultado = reagendar_cita(conn, "cita-1", "2025-01-20", "13:00:00",
                               {"id_usuario": "tat-1", "rol": "tatuador"},
                               id_motivo=2)

    assert resultado["id_cita"] == "cita-nueva"
    assert resultado["id_cita_anterior"] == "cita-1"
    args = cur.execute.call_args_list
    update_calls = [c for c in args if "UPDATE public.citas" in str(c)]
    insert_calls = [c for c in args if "INSERT INTO public.citas" in str(c)]
    assert len(update_calls) >= 1
    assert len(insert_calls) >= 1
    # El UPDATE (Cancelada) debe ir antes del INSERT (Reagendada)
    assert args.index(update_calls[0]) < args.index(insert_calls[0])
    assert any("estado_cita = 'Cancelada'" in str(c) and "id_motivo = %s" in str(c)
               for c in update_calls)
    assert any("'Reagendada'" in str(c) for c in insert_calls)


def test_reagendar_cita_cancela_todas_las_activas_antes_de_insertar(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"id_cita": "cita-1", "id_cotizacion": "cot-1", "id_tatuador": "tat-1",
         "estado_cita": "Agendada", "cot_tatuador": "tat-1"},
        {"id_cita": "cita-nueva"},
        {"total_pagado": 30000, "estado_caja": "Abono pendiente", "monto_cotizado": 50000},
    ]
    cur.fetchall.return_value = [
        {"id_cita": "cita-1"}, {"id_cita": "cita-2"},
    ]

    resultado = reagendar_cita(conn, "cita-1", "2025-01-20", "13:00:00",
                               {"id_usuario": "tat-1", "rol": "tatuador"},
                               id_motivo=5)

    assert resultado["id_cita"] == "cita-nueva"
    args = cur.execute.call_args_list
    update_calls = [c for c in args if "UPDATE public.citas" in str(c)]
    insert_calls = [c for c in args if "INSERT INTO public.citas" in str(c)]
    assert len(update_calls) == 1
    assert len(insert_calls) == 1
    assert args.index(update_calls[0]) < args.index(insert_calls[0])
    update_sql = update_calls[0][0][0]
    update_params = update_calls[0][0][1]
    assert "estado_cita = 'Cancelada'" in update_sql
    assert "id_motivo = %s" in update_sql
    assert update_params == (5, "cot-1")
    assert "estado_cita IN ('Agendada', 'Reagendada')" in update_sql


def test_reagendar_cita_sin_cita_activa_raise(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {
        "id_cita": "cita-9", "id_cotizacion": "cot-9", "id_tatuador": "tat-1",
        "estado_cita": "Cancelada", "cot_tatuador": "tat-1",
    }
    cur.fetchall.return_value = []

    with pytest.raises(ValueError, match="No hay una cita activa para reagendar."):
        reagendar_cita(conn, "cita-9", "2025-01-20", "13:00:00",
                       {"id_usuario": "tat-1", "rol": "tatuador"},
                       id_motivo=2)

    calls = cur.execute.call_args_list
    assert not any("INSERT INTO public.citas" in str(call) for call in calls)
    conn.commit.assert_not_called()


def test_reagendar_cita_desde_abono_pendiente_pasa_a_abonado_confirmado(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"id_cita": "cita-1", "id_cotizacion": "cot-1", "id_tatuador": "tat-1",
         "estado_cita": "Agendada", "cot_tatuador": "tat-1"},
        {"id_cita": "cita-nueva"},
        {"total_pagado": 30000, "estado_caja": "Abono pendiente", "monto_cotizado": 50000},
    ]
    cur.fetchall.return_value = [{"id_cita": "cita-1"}]

    reagendar_cita(conn, "cita-1", "2025-01-20", "13:00:00",
                   {"id_usuario": "tat-1", "rol": "tatuador"},
                   id_motivo=2)

    args = cur.execute.call_args_list
    assert any("estado_caja = 'Abonado/confirmado'" in str(call) for call in args)


def test_cancelar_cita_requiere_id_motivo(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {
        "id_cita": "cita-1", "estado_cita": "Agendada", "id_tatuador": "tat-1",
    }

    # Sin rol dueño y sin ser el tatuador -> no permiso
    with pytest.raises(ValueError, match="permiso"):
        cancelar_cita(conn, "cita-1", 1, {"id_usuario": "otro-user", "rol": "tatuador"})


def test_cancelar_cita_tatuador_propio(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {
        "id_cita": "cita-1", "estado_cita": "Agendada", "id_tatuador": "tat-1",
    }

    resultado = cancelar_cita(conn, "cita-1", 1,
                              {"id_usuario": "tat-1", "rol": "tatuador"})

    assert resultado == {"id_cita": "cita-1"}
    args = cur.execute.call_args[0][0]
    assert "estado_cita = 'Cancelada'" in args
    assert "id_motivo = %s" in args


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


def test_marcar_atendida(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {
        "id_cita": "cita-1", "estado_cita": "Agendada", "id_tatuador": "tat-1",
    }

    resultado = marcar_atendida(conn, "cita-1",
                                {"id_usuario": "tat-1", "rol": "tatuador"})

    assert resultado == {"id_cita": "cita-1"}
    args = cur.execute.call_args[0][0]
    assert "estado_cita = 'Atendida'" in args


def test_marcar_atendida_no_agendada_raise(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {
        "id_cita": "cita-1", "estado_cita": "Cancelada", "id_tatuador": "tat-1",
    }

    with pytest.raises(ValueError, match="Agendada"):
        marcar_atendida(conn, "cita-1",
                        {"id_usuario": "tat-1", "rol": "tatuador"})


def test_obtener_bloques_libres_retorna_todos_disponibles(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"disponible": True},   # 10:00
        {"disponible": True},   # 13:00
        {"disponible": True},   # 16:00
        {"disponible": True},   # 18:00
    ]

    resultado = obtener_bloques_libres(conn, "2025-01-15", "tat-1")

    assert resultado == ["10:00", "13:00", "16:00", "18:00"]
    assert cur.execute.call_count == 4


def test_obtener_bloques_libres_retorna_parciales(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"disponible": True},   # 10:00 libre
        {"disponible": False},  # 13:00 ocupado
        {"disponible": True},   # 16:00 libre
        {"disponible": False},  # 18:00 ocupado
    ]

    resultado = obtener_bloques_libres(conn, "2025-01-15", "tat-1")

    assert resultado == ["10:00", "16:00"]


def test_obtener_bloques_libres_ninguno_disponible(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {"disponible": False}

    resultado = obtener_bloques_libres(conn, "2025-01-15", "tat-1")

    assert resultado == []
