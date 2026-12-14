import streamlit as st


_MODULE_TEMPORARY_KEYS = {
    "inicio": (),
    "cotizacion": (
        "filtro_cot_texto",
        "filtro_cot_estado",
        "wizard_cli_reset",
        "wizard_cliente_existente",
        "wizard_cli_nacimiento",
        "wizard_cli_autorizacion",
        "wizard_datos_cliente",
        "wizard_datos_tatuaje",
        "wizard_tat_estilo",
        "wizard_tat_zona",
        "wizard_tat_tamano",
        "wizard_cot_monto",
        "wizard_tat_resp",
        "wizard_opt_instagram",
        "wizard_opt_categoria",
        "wizard_opt_sexo",
        "wizard_opt_ciudad",
        "wizard_opt_obs",
        "wizard_opt_enc",
        "abono_monto_ficha",
        "abono_tipo_ficha",
        "agendar_fecha_ficha",
        "agendar_bloque_ficha",
        "agendar_fecha_seleccionada",
        "cliente_nombre",
        "cotizacion_estado",
        "cotizacion_paso",
        "id_cliente",
        "id_cotizacion_abierta",
        "id_tatuaje",
        "mostrar_abono",
        "mostrar_agendar",
        "mostrar_cancelar_cita",
        "mostrar_cancelar_cot",
        "mostrar_finalizar",
        "mostrar_reagendar",
        "reagendar_fecha_seleccionada",
        "wizard_cot_responsable",
        "wizard_cot_responsable_id",
        "cotizacion_seleccionada_id",
    ),
    "agenda": (
        "id_cotizacion_para_agenda",
        "agenda_tatuador_sel",
    ),
    "clientes": (
        "clientes_busca_texto",
        "clientes_filtro_ciudad",
        "clientes_filtro_medio",
        "clientes_page",
        "cliente_ficha_id",
        "ficha_edad",
        "ficha_medio",
        "ficha_sexo",
        "ficha_ciudad",
        "ficha_nueva_obs",
        "ficha_nueva_enc",
    ),
    "seguimiento": (
        "cerrar_id",
        "cerrar_tipo",
        "cerrar_motivo",
        "cerrar_motivo_select",
    ),
    "planilla": (
        "planilla_file",
        "importacion_planilla_preview",
        "importacion_planilla_aviso",
    ),
    "reportes": ("rep_inicio", "rep_fin"),
    "usuarios": (),
    "mi_cuenta": (),
}

_MODULE_ROOT_STATE = {
    "cotizacion": {
        "cotizacion_estado": "listado",
        "id_cotizacion_abierta": None,
        "cotizacion_seleccionada_id": None,
        "cotizacion_paso": 1,
        "mostrar_abono": False,
        "id_cliente": None,
        "id_cotizacion": None,
        "wizard_cot_monto_valor": None,
        "wizard_cli_reset": 0,
    },
    "agenda": {"cal_offset": 0},
    "clientes": {"cliente_ficha_id": None, "clientes_page": 1},
    "seguimiento": {
        "cerrar_id": None,
        "cerrar_tipo": None,
        "cerrar_motivo": "",
    },
}

_PAGE_MODULE = {}


def reset_module_view(target_module):
    if target_module not in _MODULE_TEMPORARY_KEYS:
        raise ValueError(f"Módulo sin vista raíz configurada: {target_module}")

    current_page = st.session_state.get("page")
    current_module = _PAGE_MODULE.get(current_page, current_page)
    modules_to_reset = []
    for module in (current_module, target_module):
        if module in _MODULE_TEMPORARY_KEYS and module not in modules_to_reset:
            modules_to_reset.append(module)

    for module in modules_to_reset:
        for key in _MODULE_TEMPORARY_KEYS[module]:
            if key in st.session_state:
                del st.session_state[key]

        # Limpieza por prefijo para claves dinámicas con sufijo (wizard_cli_*, wizard_busca_cliente*)
        if module == "cotizacion":
            for k in list(st.session_state.keys()):
                if k.startswith("wizard_cli_") or k.startswith("wizard_busca_cliente"):
                    del st.session_state[k]

        if module == "planilla":
            st.session_state["planilla_file_reset"] = (
                st.session_state.get("planilla_file_reset", 0) + 1
            )

    st.session_state["page"] = target_module
    for module in modules_to_reset:
        for key, value in _MODULE_ROOT_STATE.get(module, {}).items():
            st.session_state[key] = value