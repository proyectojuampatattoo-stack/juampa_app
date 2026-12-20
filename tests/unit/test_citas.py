"""Pruebas unitarias para backend/app/services/citas.py"""
from datetime import date, datetime, time
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

import pytest

from app.services.citas import (
    crear_cita,
    marcar_citas_vencidas_atendidas,
    cancelar_cita,
    obtener_citas,
    obtener_bloques_libres,
    reagendar_cita,
    marcar_atendida,
)


@pytest.fixture(autouse=True)
def freeze_ahora_chile():
    fixed = datetime(2025, 1, 1, 9, 0, tzinfo=ZoneInfo("America/Santiago"))

    def _fake_ahora_chile(ahora=None):
        if ahora is None:
            return fixed
        if ahora.tzinfo is None:
            return ahora.replace(tzinfo=ZoneInfo("America/Santiago"))
        return ahora.astimezone(ZoneInfo("America/Santiago"))

    with patch("app.services.citas._ahora_chile", _fake_ahora_chile):
        yield


def test_marcar_citas_vencidas_atendidas_respeta_limite_del_bloque(
    mock_db, usuario_dueno
):
    conn, cur = mock_db
    cur.fetchall.return_value = [
        {
            "id_cita": "cita-pasada",
            "fecha_cita": date(2026, 11, 21),
            "hora_bloque": time(14, 59),
        },
        {
            "id_cita": "cita-en-limite",
            "fecha_cita": date(2026, 11, 21),
            "hora_bloque": time(15, 0),
        },
        {
            "id_cita": "cita-futura",
            "fecha_cita": date(2026, 11, 21),
            "hora_bloque": time(15, 1),
        },
    ]

    resultado = marcar_citas_vencidas_atendidas(
        conn,
        usuario_dueno,
        ahora=datetime(2026, 11, 21, 15, 0, tzinfo=ZoneInfo("America/Santiago")),
    )

    assert resultado == ["cita-pasada", "cita-en-limite"]
    actualizaciones = cur.execute.call_args_list[1:]
    assert [llamada.args[1] for llamada in actualizaciones] == [
        ("cita-pasada",),
        ("cita-en-limite",),
    ]
    assert all(
        "estado_cita IN ('Agendada', 'Reagendada')" in llamada.args[0]
        for llamada in actualizaciones
    )


def test_marcar_citas_vencidas_atendidas_filtra_cotizacion_del_tatuador(
    mock_db, usuario_tatuador
):
    conn, cur = mock_db
    cur.fetchall.return_value = []

    marcar_citas_vencidas_atendidas(
        conn, usuario_tatuador, id_cotizacion="cot-1",
        ahora=datetime(2026, 11, 21, 15, 0),
    )

    consulta, parametros = cur.execute.call_args.args
    assert "c.id_tatuador = %s" in consulta
    assert "ci.id_cotizacion = %s" in consulta
    assert parametros == (usuario_tatuador["id_usuario"], "cot-1")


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


def test_crear_cita_bloque_pasado_raise(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"disponible": True},           # fn_bloque_disponible
        None,                           # no hay cita activa previa
        {"total_pagado": 20000},        # total pagado antes del INSERT
    ]

    datos = MagicMock(
        id_cotizacion="cot-1",
        fecha_cita="2024-01-15",
        hora_bloque="10:00:00",
        id_tatuador="tat-1",
        id_motivo=None,
        estado_cita="Agendada",
    )
    usuario = {"id_usuario": "tat-1", "rol": "tatuador"}

    with pytest.raises(ValueError, match="ya pasó"):
        crear_cita(conn, datos, usuario)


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
        {"total_pagado": 25000},
        {"id_cita": "cita-1"},
        {"total_pagado": 25000, "estado_caja": "Abono pendiente", "monto_cotizado": 30000},
    ]

    datos = MagicMock(
        id_cotizacion="cot-1", fecha_cita="2025-01-15", hora_bloque="10:00:00",
        id_tatuador="tat-1", id_motivo=None, estado_cita="Agendada",
    )
    crear_cita(conn, datos, {"id_usuario": "tat-1", "rol": "tatuador"})

    calls = cur.execute.call_args_list
    assert any("estado_caja = 'Abonado/confirmado'" in str(call) for call in calls)
    assert not any("estado_caja = 'Abono pendiente'" in str(call) for call in calls)


def test_crear_nueva_sesion_reutiliza_abono_de_la_cotizacion(mock_db):
    conn, cur = mock_db
    cur.fetchall.return_value = []
    cur.fetchone.side_effect = [
        {"disponible": True},
        None,
        {"total_pagado": 25000},
        {"id_cita": "cita-2"},
        {"total_pagado": 25000, "estado_caja": "Abonado/confirmado", "monto_cotizado": 30000},
    ]
    datos = MagicMock(
        id_cotizacion="cot-1", fecha_cita="2026-11-25", hora_bloque="13:00:00",
        id_tatuador="tat-1", id_motivo=None, estado_cita="Agendada",
    )

    resultado = crear_cita(
        conn, datos, {"id_usuario": "tat-1", "rol": "tatuador"}
    )

    assert resultado == {"id_cita": "cita-2"}
    assert any("INSERT INTO public.citas" in llamada.args[0] for llamada in cur.execute.call_args_list)
    assert not any("INSERT INTO public.pagos" in llamada.args[0] for llamada in cur.execute.call_args_list)


def test_reagendar_cita_actualiza_estado(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"id_cita": "cita-1", "id_cotizacion": "cot-1", "id_tatuador": "tat-1",
         "estado_cita": "Agendada", "cot_tatuador": "tat-1"},
        {"total_abonos": 20000, "reagendamientos": 0},
        {"id_cita": "cita-nueva"},
        {"total_pagado": 50000, "estado_caja": "Abono pendiente", "monto_cotizado": 50000},
    ]
    cur.fetchall.side_effect = [[], [{"id_cita": "cita-1"}]]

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
        {"total_abonos": 30000, "reagendamientos": 0},
        {"id_cita": "cita-nueva"},
        {"total_pagado": 30000, "estado_caja": "Abono pendiente", "monto_cotizado": 50000},
    ]
    cur.fetchall.side_effect = [
        [],
        [{"id_cita": "cita-1"}, {"id_cita": "cita-2"}],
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
    cur.fetchall.side_effect = [[], []]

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
        {"total_abonos": 30000, "reagendamientos": 0},
        {"id_cita": "cita-nueva"},
        {"total_pagado": 30000, "estado_caja": "Abono pendiente", "monto_cotizado": 50000},
    ]
    cur.fetchall.side_effect = [[], [{"id_cita": "cita-1"}]]

    reagendar_cita(conn, "cita-1", "2025-01-20", "13:00:00",
                   {"id_usuario": "tat-1", "rol": "tatuador"},
                   id_motivo=2)

    args = cur.execute.call_args_list
    assert any("estado_caja = 'Abonado/confirmado'" in str(call) for call in args)


def test_reagendar_segunda_vez_con_un_solo_abono_raise(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"id_cita": "cita-1", "id_cotizacion": "cot-1", "id_tatuador": "tat-1",
         "estado_cita": "Agendada", "cot_tatuador": "tat-1"},
        {"total_abonos": 20000, "reagendamientos": 1},
    ]
    cur.fetchall.side_effect = [[], [{"id_cita": "cita-1"}]]

    with pytest.raises(ValueError, match="Este abono ya cubrió un reagendamiento"):
        reagendar_cita(conn, "cita-1", "2025-01-20", "13:00:00",
                       {"id_usuario": "tat-1", "rol": "tatuador"},
                       id_motivo=2)

    calls = cur.execute.call_args_list
    assert not any("UPDATE public.citas" in str(call) for call in calls)
    assert not any("INSERT INTO public.citas" in str(call) for call in calls)
    conn.commit.assert_not_called()


def test_reagendar_segunda_vez_con_dos_abonos_ok(mock_db):
    conn, cur = mock_db
    cur.fetchone.side_effect = [
        {"id_cita": "cita-1", "id_cotizacion": "cot-1", "id_tatuador": "tat-1",
         "estado_cita": "Agendada", "cot_tatuador": "tat-1"},
        {"total_abonos": 40000, "reagendamientos": 1},
        {"id_cita": "cita-nueva"},
        {"total_pagado": 40000, "estado_caja": "Abono pendiente", "monto_cotizado": 50000},
    ]
    cur.fetchall.side_effect = [[], [{"id_cita": "cita-1"}]]

    resultado = reagendar_cita(conn, "cita-1", "2025-01-20", "13:00:00",
                               {"id_usuario": "tat-1", "rol": "tatuador"},
                               id_motivo=2)

    assert resultado["id_cita"] == "cita-nueva"
    conn.commit.assert_called_once()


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


def test_cancelar_cita_vencida_no_puede_cancelarse_despues_de_atendida(mock_db):
    conn, cur = mock_db
    cur.fetchall.return_value = [
        {
            "id_cita": "cita-1",
            "fecha_cita": date(2000, 1, 1),
            "hora_bloque": time(10, 0),
        }
    ]
    cur.fetchone.return_value = {
        "id_cita": "cita-1",
        "estado_cita": "Atendida",
        "id_tatuador": "tat-1",
    }

    with pytest.raises(ValueError, match="Solo se puede cancelar una cita activa"):
        cancelar_cita(
            conn,
            "cita-1",
            1,
            {"id_usuario": "tat-1", "rol": "tatuador"},
        )

    assert not any(
        "SET estado_cita = 'Cancelada'" in llamada.args[0]
        for llamada in cur.execute.call_args_list
    )
    conn.commit.assert_not_called()


def test_obtener_citas_dueno_ve_todas(mock_db, usuario_dueno):
    conn, cur = mock_db
    cur.fetchall.side_effect = [[], [{"id_cita": "cita-1"}]]

    resultado = obtener_citas(conn, usuario_dueno)

    assert len(resultado) == 1
    args = cur.execute.call_args[0][0]
    assert "WHERE c.id_tatuador" not in args


def test_obtener_citas_tatuador_filtra_por_id(mock_db, usuario_tatuador):
    conn, cur = mock_db
    cur.fetchall.side_effect = [[], []]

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


def test_marcar_atendida_reagendada_ok(mock_db):
    conn, cur = mock_db
    cur.fetchone.return_value = {
        "id_cita": "cita-1", "estado_cita": "Reagendada", "id_tatuador": "tat-1",
    }

    resultado = marcar_atendida(conn, "cita-1",
                                {"id_usuario": "tat-1", "rol": "tatuador"})

    assert resultado == {"id_cita": "cita-1"}
    args = cur.execute.call_args_list[-1][0][0]
    assert "SET estado_cita = 'Atendida'" in args
    conn.commit.assert_called_once()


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


def test_marcar_citas_vencidas_atendidas_recibe_conexion_no_contextmanager():
    """Detecta el bug: si get_db() se llama sin 'with', se pasa un context manager
    a marcar_citas_vencidas_atendidas, que espera un objeto con .cursor()."""
    from contextlib import contextmanager
    import pytest

    # Simula qué pasa si get_db() devuelve un context manager en lugar de una conexión
    @contextmanager
    def _fake_get_db():
        yield "FAKE_CONTEXT_MANAGER"

    fake_db = _fake_get_db()

    with pytest.raises(AttributeError, match="cursor"):
        from app.services.citas import marcar_citas_vencidas_atendidas
        marcar_citas_vencidas_atendidas(fake_db, {"id_usuario": "u", "rol": "dueno"}, "cot-1")


def test_crear_cita_feriado_raise(mock_db):
    """No se puede agendar en feriado (2026-12-08) sin tocar la base."""
    conn, cur = mock_db
    datos = MagicMock(
        id_cotizacion="cot-1",
        fecha_cita="2026-12-08",
        hora_bloque="10:00:00",
        id_tatuador="tat-1",
        id_motivo=None,
        estado_cita="Agendada",
    )
    usuario = {"id_usuario": "tat-1", "rol": "tatuador"}

    with pytest.raises(ValueError, match="No se puede agendar en un feriado"):
        crear_cita(conn, datos, usuario)

    cur.execute.assert_not_called()
    conn.commit.assert_not_called()


def test_reagendar_cita_feriado_raise(mock_db):
    """No se puede reagendar a feriado (2026-12-08) sin tocar la base."""
    conn, cur = mock_db
    cur.fetchone.return_value = {
        "id_cita": "cita-1", "id_cotizacion": "cot-1", "id_tatuador": "tat-1",
        "estado_cita": "Agendada", "cot_tatuador": "tat-1",
    }
    cur.fetchall.side_effect = [[], [{"id_cita": "cita-1"}]]

    with pytest.raises(ValueError, match="No se puede reagendar en un feriado"):
        reagendar_cita(
            conn, "cita-1", "2026-12-08", "13:00:00",
            {"id_usuario": "tat-1", "rol": "tatuador"},
            id_motivo=2,
        )

    cur.execute.assert_not_called()
    conn.commit.assert_not_called()


def test_obtener_bloques_libres_excluye_feriado(mock_db):
    """El 2026-12-08 es feriado: no debe devolver ningún bloque."""
    conn, cur = mock_db
    cur.fetchone.return_value = {"disponible": True}

    resultado = obtener_bloques_libres(conn, "2026-12-08", "tat-1")

    assert resultado == []
    cur.execute.assert_not_called()


def test_obtener_bloques_libres_excluye_bloque_pasado(mock_db):
    """Un bloque ya pasado no se devuelve como disponible."""
    conn, cur = mock_db
    cur.fetchone.return_value = {"disponible": True}

    # ahora congelado: 2025-01-01 09:00; fecha pasada: 2024-12-31
    resultado = obtener_bloques_libres(conn, "2024-12-31", "tat-1")

    assert resultado == []
    cur.execute.assert_not_called()


# 