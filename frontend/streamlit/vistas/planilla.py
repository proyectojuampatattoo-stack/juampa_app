import hashlib

import streamlit as st

from components.kpi_cards import alert, pagina_header, panel_title
from theme import load_theme
from app.services import importacion_planilla as importacion_svc
from utils.session import is_dueno, is_tatuador


_ESTILO_PLANILLA = """
<style>
.planilla-card {
    background: var(--ui-surface-inset);
    border: 1px solid var(--ui-border);
    border-radius: 10px;
    padding: 1.15rem 1.3rem;
    margin-bottom: 0.75rem;
}
.planilla-sub {
    color: var(--ui-muted);
    font-size: 0.875rem;
    line-height: 1.5;
    margin: 0.25rem 0 0 0;
}
.planilla-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 12rem), 1fr));
    gap: 0.75rem 1.25rem;
    margin-top: 0.5rem;
}
.planilla-item-label {
    color: var(--ui-muted);
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
.planilla-item-val {
    color: var(--ui-text);
    font-size: 0.85rem;
    margin-top: 0.15rem;
}
[data-testid="stFileUploader"] section {
    background-color: var(--ui-surface-inset) !important;
    border: 1px dashed var(--ui-border) !important;
    border-radius: 10px !important;
    padding: 0.9rem 1rem !important;
}
[data-testid="stFileUploader"] section button {
    background-color: var(--ui-surface-raised) !important;
    color: var(--ui-text) !important;
    border: 1px solid var(--ui-border) !important;
    border-radius: 8px !important;
}
[data-testid="stFileUploader"] section button:hover {
    background-color: var(--ui-hover) !important;
    border-color: var(--ui-border) !important;
}
[data-testid="stFileUploader"] section small,
[data-testid="stFileUploader"] section span[data-testid="stFileUploaderDropzoneInstructions"] small {
    display: none !important;
}
.planilla-metricas {
    background: var(--ui-surface-inset);
    border: 1px solid var(--ui-border);
    border-radius: 10px;
    padding: 1rem 1.25rem;
    margin-bottom: 1rem;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 7.5rem), 1fr));
    gap: 0.75rem;
}
.planilla-metrica {
    display: flex;
    flex-direction: column;
    gap: 0.25rem;
}
.planilla-metrica-label {
    color: var(--ui-muted);
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    font-weight: 600;
    line-height: 1.2;
}
.planilla-metrica-valor {
    color: var(--ui-text);
    font-size: 1.25rem;
    font-weight: 700;
    line-height: 1.2;
}
[data-testid="stDataFrame"] {
    background: var(--ui-surface-inset) !important;
    border: 1px solid var(--ui-border) !important;
    border-radius: 10px !important;
    overflow: hidden !important;
}
[data-testid="stDataFrame"] div[role="columnheader"] {
    color: var(--ui-muted) !important;
    background: var(--ui-table-header) !important;
    border-bottom: 1px solid var(--ui-border) !important;
    font-size: 0.75rem !important;
    text-transform: uppercase !important;
    letter-spacing: 0.04em !important;
    font-weight: 600 !important;
    padding: 0.5rem 0.75rem !important;
}
[data-testid="stDataFrame"] div[role="gridcell"] {
    color: var(--ui-text) !important;
    background: var(--ui-table-cell) !important;
    border-bottom: 1px solid var(--ui-border-soft) !important;
    font-size: 0.85rem !important;
    padding: 0.5rem 0.75rem !important;
}
@media (max-width: 900px) {
    .planilla-grid,
    .planilla-metricas {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}
@media (max-width: 640px) {
    .planilla-grid,
    .planilla-metricas {
        grid-template-columns: minmax(0, 1fr);
    }
    .planilla-card,
    .planilla-metricas {
        padding: 0.85rem;
    }
}
</style>
"""


def _valor_texto(valor):
    if valor is None or valor == "":
        return ""
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    if isinstance(valor, (int, float)):
        return str(valor)
    return str(valor).strip()


def _mostrar_resumen(resultado):
    st.markdown(
        '<div class="planilla-metricas">'
        + "".join(
            f'<div class="planilla-metrica">'
            f'<div class="planilla-metrica-label">{etiqueta}</div>'
            f'<div class="planilla-metrica-valor">{valor}</div>'
            f"</div>"
            for etiqueta, valor in [
                ("Filas", resultado["total"]),
                ("Listas", resultado["listos"]),
                ("Importadas", resultado["importadas"]),
                ("Ya importadas", resultado["ya_importadas"]),
                ("Con error", resultado["errores"]),
            ]
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    etiquetas = {
        "lista": "Lista para importar",
        "importada": "Importada",
        "ya_importada": "Ya importada",
        "omitida": "Omitida por permisos",
        "error": "Requiere revisión",
    }
    filas = []
    for fila in resultado["filas"]:
        resumen = fila.get("resumen_fila") or {}
        fecha = _valor_texto(resumen.get("fecha_cita", ""))
        hora = _valor_texto(resumen.get("hora_bloque", ""))
        filas.append({
            "Fila": _valor_texto(fila["fila"]),
            "Cliente": _valor_texto(resumen.get("cliente", "")),
            "Teléfono": _valor_texto(resumen.get("telefono", "")),
            "Estado caja": _valor_texto(resumen.get("estado_caja", "")),
            "Cotizado": _valor_texto(resumen.get("monto_cotizado", "")),
            "Abono": _valor_texto(resumen.get("monto_abono", "")),
            "Cita": f"{fecha} {hora}".strip(),
            "Estado": _valor_texto(etiquetas.get(fila["estado"], fila["estado"])),
            "Detalle": _valor_texto(fila["detalle"]),
        })
    if filas:
        st.dataframe(filas, width="stretch", hide_index=True)


def render():
    load_theme()
    st.markdown(_ESTILO_PLANILLA, unsafe_allow_html=True)

    user = st.session_state.get("user")
    if not user:
        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
        return

    id_usuario = user.get("id_usuario")
    if not (is_dueno() or is_tatuador()):
        alert("Solo el dueño o el tatuador pueden importar planillas.", "error")
        if st.button("Volver al Inicio", type="secondary", width="stretch"):
            st.session_state.page = "inicio"
            st.rerun()
        return

    aviso_importacion = st.session_state.pop("importacion_planilla_aviso", None)
    if aviso_importacion:
        if aviso_importacion["tipo"] == "error":
            alert(aviso_importacion["mensaje"], "warning")
        else:
            st.success(aviso_importacion["mensaje"])

    pagina_header("Importación de Planilla")

    panel_title("Importar datos desde Excel")
    st.markdown(
        """
        <div class="planilla-card">
            <p class="planilla-sub">
                El proceso valida clientes, tatuajes, cotizaciones, pagos y citas.
                Primero prepara el archivo, revisa la vista previa y confirma la importación.
                No se guardará ninguna fila hasta que pulses el botón de importación.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    archivo = st.file_uploader(
        "Seleccionar planilla .xlsx",
        type=["xlsx"],
        key=f"planilla_file_{st.session_state.get('planilla_file_reset', 0)}",
    )

    if archivo:
        contenido = archivo.getvalue()
        huella_archivo = hashlib.sha256(contenido).hexdigest()
        st.info(f"Archivo seleccionado: {archivo.name} ({archivo.size} bytes)")

        if st.button(
            "Preparar archivo y generar vista previa",
            type="primary",
            width="stretch",
            key="planilla_preparar",
        ):
            st.session_state.pop("importacion_planilla_preview", None)
            try:
                preparado = importacion_svc.preparar_planilla(contenido)
                if preparado["ids_invalidos"]:
                    alert(
                        f"Se encontraron {preparado['ids_invalidos']} ID(s) de fila inválido(s). "
                        "Corrige esas celdas y vuelve a subir el archivo.",
                        "error",
                    )
                elif preparado["requiere_reupload"]:
                    st.download_button(
                        "Descargar planilla preparada",
                        data=preparado["contenido_preparado"],
                        file_name=f"{archivo.name.rsplit('.', 1)[0]}_preparada.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        width="stretch",
                        key="planilla_descargar_preparada",
                    )
                    st.warning(
                        f"Se agregaron {preparado['ids_agregados']} ID(s) estables. "
                        "Descarga el archivo, ábrelo y guárdalo en Excel o Google Sheets "
                        "para recalcular la columna revision; luego vuelve a subirlo."
                    )
                else:
                    resultado = importacion_svc.previsualizar_planilla(
                        preparado["contenido_preparado"], id_usuario
                    )
                    st.session_state["importacion_planilla_preview"] = {
                        "huella": huella_archivo,
                        "id_usuario": str(id_usuario),
                        "resultado": resultado,
                    }
            except Exception as exc:
                alert(str(exc), "error")

        vista_previa = st.session_state.get("importacion_planilla_preview")
        if vista_previa:
            if (
                vista_previa["huella"] != huella_archivo
                or vista_previa["id_usuario"] != str(id_usuario)
            ):
                st.warning(
                    "El archivo o usuario cambió. Genera una nueva vista previa antes de importar."
                )
            else:
                resultado = vista_previa["resultado"]
                st.divider()
                panel_title("Vista previa de importación")
                _mostrar_resumen(resultado)

                if resultado["errores"] or resultado["omitidas"]:
                    st.caption(
                        "Solo se importarán las filas listas. Las filas con error u omitidas "
                        "permanecerán sin cambios en la base de datos."
                    )

                puede_importar = resultado["listos"] > 0
                if st.button(
                    f"Importar {resultado['listos']} fila(s) lista(s)",
                    type="primary",
                    width="stretch",
                    disabled=not puede_importar,
                    key="planilla_confirmar_importacion",
                ):
                    try:
                        importado = importacion_svc.importar_planilla(contenido, id_usuario)
                        st.session_state["importacion_planilla_preview"] = {
                            "huella": huella_archivo,
                            "id_usuario": str(id_usuario),
                            "resultado": importado,
                        }
                        if importado["errores"]:
                            st.session_state["importacion_planilla_aviso"] = {
                                "tipo": "error",
                                "mensaje": (
                                    f"Se importaron {importado['importadas']} fila(s); "
                                    f"{importado['errores']} no pudieron importarse. "
                                    "Revisa el detalle de la vista previa."
                                ),
                            }
                        elif importado["importadas"]:
                            st.session_state["importacion_planilla_aviso"] = {
                                "tipo": "success",
                                "mensaje": (
                                    f"Se importaron {importado['importadas']} fila(s) correctamente."
                                ),
                            }
                        st.rerun()
                    except Exception as exc:
                        alert(str(exc), "error")

    st.divider()
    panel_title("Antes de subir tu planilla")
    st.markdown(
        "- Datos completos de cliente, diseño y monto (abono mín. $20.000 y bloques 10:00, 13:00, 16:00 o 18:00 si hay cita).\n"
        "- Tatuadores solo importan sus filas; el dueño puede importar las de todo el estudio.\n"
        "- Filas ya importadas se omiten y las con error se revisan en la vista previa antes de guardar.",
        unsafe_allow_html=False,
    )
