import pytest

import utils.navigation as navigation


@pytest.mark.parametrize(
    ("module", "temporary", "expected"),
    [
        (
            "cotizacion",
            {
                "cotizacion_estado": "ficha",
                "id_cotizacion_abierta": "cot-1",
                "id_cliente": "cli-1",
                "filtro_cot_texto": "anterior",
                "wizard_cli_reset": 5,
                "wizard_cliente_existente": {"nombre": "Test Cliente"},
                "wizard_cli_nombre": "Sin guardar",
                "wizard_datos_tatuaje": {"estilo": "Tradicional"},
                "agendar_fecha_seleccionada": "agendar_pendiente",
                "cliente_nombre": "Nombre del cliente",
                "cotizacion_estado": "ficha",  # se mantendrá el estado original tras el reset
                "cotizacion_paso": 1,
                "id_cliente": "cli-1",
                "id_cotizacion_abierta": "cot-1",
                "id_tatuaje": None,
                "mostrar_abono": False,
                "mostrar_agendar": False,
                "mostrar_cancelar_cita": None,
                "mostrar_cancelar_cot": None,
                "mostrar_finalizar": None,
                "mostrar_reagendar": False,
                "reagendar_fecha_seleccionada": None,
                "wizard_cot_responsable": "responsable",
                "wizard_cot_responsable_id": None,
            },
            {
                "cotizacion_estado": "listado",
                "id_cotizacion_abierta": None,
                "cotizacion_seleccionada_id": None,
                "cotizacion_paso": 1,
                "id_cliente": None,
                "mostrar_abono": False,
                "wizard_cli_reset": 0,
            },
        ),
        (
            "agenda",
            {
                "id_cotizacion_para_agenda": "cot-1",
                "agenda_tatuador_sel": "Tatuador",
                "cal_offset": 4,
            },
            {"cal_offset": 0},
        ),
        (
            "clientes",
            {
                "cliente_ficha_id": "cli-1",
                "clientes_page": 4,
                "clientes_busca_texto": "anterior",
                "ficha_nueva_obs": "Sin guardar",
            },
            {"cliente_ficha_id": None, "clientes_page": 1},
        ),
        (
            "seguimiento",
            {
                "cerrar_id": "cot-1",
                "cerrar_tipo": "reaccion",
                "cerrar_motivo": "No responde",
                "cerrar_motivo_select": "Otro",
            },
            {"cerrar_id": None, "cerrar_tipo": None, "cerrar_motivo": ""},
        ),
        (
            "planilla",
            {
                "planilla_file": "archivo.xlsx",
                "planilla_file_reset": 0,
                "importacion_planilla_preview": {"resultado": "anterior"},
                "importacion_planilla_aviso": {"mensaje": "anterior"},
            },
            {"planilla_file_reset": 1},
        ),
        (
            "reportes",
            {"rep_inicio": "fecha anterior", "rep_fin": "fecha anterior"},
            {},
        ),
        ("inicio", {}, {}),
    ],
)
def test_reset_module_view_sets_root_and_preserves_auth(
    session_state, monkeypatch, module, temporary, expected
):
    user = {"id_usuario": "user-1", "rol": "dueno"}
    session_state.update(
        {
            "page": module,
            "access_token": "token-1",
            "user": user,
            **temporary,
        }
    )
    monkeypatch.setattr(
        navigation.st, "session_state", session_state, raising=False
    )

    navigation.reset_module_view(module)

    assert session_state["page"] == module
    assert session_state["access_token"] == "token-1"
    assert session_state["user"] is user
    for key, value in expected.items():
        assert session_state[key] == value
    for key in temporary:
        if key not in expected:
            assert key not in session_state


def test_reset_module_view_rejects_unconfigured_module(session_state, monkeypatch):
    monkeypatch.setattr(
        navigation.st, "session_state", session_state, raising=False
    )

    with pytest.raises(ValueError, match="vista raíz"):
        navigation.reset_module_view("modulo-desconocido")


def test_reset_module_view_clears_previous_module_before_switching(
    session_state, monkeypatch
):
    session_state.update(
        {
            "page": "cotizacion",
            "access_token": "token-1",
            "user": {"id_usuario": "user-1", "rol": "dueno"},
            "cotizacion_estado": "ficha",
            "id_cotizacion_abierta": "cot-1",
            "wizard_cli_nombre": "Sin guardar",
            "cliente_ficha_id": "cli-1",
        }
    )
    monkeypatch.setattr(
        navigation.st, "session_state", session_state, raising=False
    )

    navigation.reset_module_view("clientes")

    assert session_state["page"] == "clientes"
    assert session_state["cotizacion_estado"] == "listado"
    assert session_state["id_cotizacion_abierta"] is None
    assert session_state["cliente_ficha_id"] is None
    assert "wizard_cli_nombre" not in session_state
    assert session_state["access_token"] == "token-1"
