import hashlib

import streamlit as st

from components.kpi_cards import alert, pagina_header, panel_title
from theme import load_theme
from app.services import importacion_planilla as importacion_svc
from utils.session import is_dueno, is_tatuador


_ESTILO_PLANILLA = """
<style>
.planilla-card {
    background: #111827;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 1.15rem 1.3rem;
    margin-bottom: 0.75rem;
}
.planilla-sub {
    color: #9ca3af;
    font-size: 0.875rem;
    line-height: 1.5;
    margin: 0.25rem 0 0 0;
}
.planilla-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.75rem 1.25rem;
    margin-top: 0.5rem;
}
.planilla-item-label {
    color: #a1a1aa;
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
.planilla-item-val {
    color: #f3f4f6;
    font-size: 0.85rem;
    margin-top: 0.15rem;
}
[data-testid="stFileUploader"] section {
    background-color: #0f172a !important;
    border: 1px dashed rgba(255, 255, 255, 0.18) !important;
    border-radius: 10px !important;
    padding: 0.9rem 1rem !important;
}
[data-testid="stFileUploader"] section button {
    background-color: #1f2937 !important;
    color: #f9fafb !important;
    border: 1px solid rgba(255, 255, 255, 0.16) !important;
    border-radius: 8px !important;
}
[data-testid="stFileUploader"] section button:hover {
    background-color: #374151 !important;
    border-color: rgba(255, 255, 255, 0.28) !important;
}
[data-testid="stFileUploader"] section small,
[data-testid="stFileUploader"] section span[data-testid="stFileUploaderDropzoneInstructions"] small {
    display: none !important;
}
</style>
"""


def _mostrar_resumen(resultado):
    metricas = st.columns(5)
    metricas[0].metric("Filas", resultado["total"])
    metricas[1].metric("Listas", resultado["listos"])
    metricas[2].metric("Importadas", resultado["importadas"])
    metricas[3].metric("Ya importadas", resultado["ya_importadas"])
    metricas[4].metric("Con error", resultado["errores"])

    etiquetas = {
        "lista": "Lista para importar",
        "importada": "Importada",
        "ya_importada": "Ya importada",
        "omitida": "Omitida por permisos",
        "error": "Requiere revisión",
    }
    filas = [
        {
            "Fila": fila["fila"],
            "ID de fila": fila["id_fila"],
            "Estado": etiquetas.get(fila["estado"], fila["estado"]),
            "Detalle": fila["detalle"],
        }
        for fila in resultado["filas"]
    ]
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
    panel_title("Datos que se conservarán")
    st.markdown(
        """
        <div class="planilla-card">
            <p class="planilla-sub">
                Cada fila representa una cotización y su sesión. Se conservan los datos
                del cliente, el diseño, el estado, el abono, la cita y, si corresponde,
                la cita anterior y la reprogramada.
            </p>
            <div class="planilla-grid">
                <div>
                    <div class="planilla-item-label">Entidades</div>
                    <div class="planilla-item-val">Clientes, tatuajes, cotizaciones, pagos y citas</div>
                </div>
                <div>
                    <div class="planilla-item-label">Validación</div>
                    <div class="planilla-item-val">Fila por fila con lote seguro antes de guardar</div>
                </div>
                <div>
                    <div class="planilla-item-label">Trazabilidad</div>
                    <div class="planilla-item-val">IDs estables y citas anteriores / reprogramadas</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
