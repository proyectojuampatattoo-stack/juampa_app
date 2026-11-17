from vistas.agenda import _mapas_ocupacion
from vistas.consultas import _mapa_ocupacion_citas
from utils.agenda import filtrar_citas_activas


def crear_cita(estado_cita, id_tatuador="tat-1", id_cita="cita-1"):
    return {
        "id_cita": id_cita,
        "fecha_cita": "2026-11-16",
        "hora_bloque": "10:00:00",
        "id_tatuador": id_tatuador,
        "estado_cita": estado_cita,
    }


def test_solo_estados_activos_ocupan_en_ambos_calendarios():
    for estado in ("Agendada", "Reagendada"):
        cita = crear_cita(estado)
        por_tatuador, por_bloque = _mapas_ocupacion([cita])
        mapa_consultas = _mapa_ocupacion_citas([cita])

        assert por_tatuador[("2026-11-16", "10:00", "tat-1")] is cita
        assert por_bloque[("2026-11-16", "10:00")] == [cita]
        assert mapa_consultas[("2026-11-16", "10:00", "tat-1")] is cita


def test_cancelada_atendida_nula_y_desconocida_no_ocupan():
    citas = [
        crear_cita("Cancelada", id_cita="cancelada"),
        crear_cita("Atendida", id_cita="atendida"),
        crear_cita(None, id_cita="sin-estado"),
        crear_cita("Estado desconocido", id_cita="desconocida"),
    ]

    por_tatuador, por_bloque = _mapas_ocupacion(citas)
    mapa_consultas = _mapa_ocupacion_citas(citas)

    assert por_tatuador == {}
    assert por_bloque == {}
    assert mapa_consultas == {}


def test_filtrar_citas_activas_no_modifica_la_lista_de_historial():
    historial = [
        crear_cita("Agendada"),
        crear_cita("Cancelada", id_cita="cancelada"),
        crear_cita("Atendida", id_cita="atendida"),
    ]

    activas = filtrar_citas_activas(historial)

    assert [cita["estado_cita"] for cita in activas] == ["Agendada"]
    assert [cita["estado_cita"] for cita in historial] == [
        "Agendada",
        "Cancelada",
        "Atendida",
    ]


def test_bloque_compartido_por_tatuadores_distintos_se_muestra_en_ambos():
    citas = [
        crear_cita("Agendada", id_tatuador="tat-1", id_cita="cita-1"),
        crear_cita("Reagendada", id_tatuador="tat-2", id_cita="cita-2"),
    ]

    por_tatuador, por_bloque = _mapas_ocupacion(citas)
    mapa_consultas = _mapa_ocupacion_citas(citas)

    assert len(por_tatuador) == 2
    assert len(por_bloque[("2026-11-16", "10:00")]) == 2
    assert len(mapa_consultas) == 2
