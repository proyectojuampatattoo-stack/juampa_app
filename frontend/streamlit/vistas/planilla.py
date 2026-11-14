import streamlit as st
from utils.db import get_db
from utils.session import is_dueno, is_tatuador
from components.kpi_cards import panel_title, alert, pagina_header
from theme import load_theme
from app.services import planilla as planilla_svc


def render():
    load_theme()

    user = st.session_state.get("user")
    if not user:
        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
        return

    id_usuario = user.get("id_usuario")

    pagina_header("Carga de Planilla")

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title("Importar Datos desde Excel")
    st.markdown(
        '<p style="color:#a1a1aa; font-size:0.875rem; margin-bottom:1rem;">Solo archivo .xlsx con los encabezados originales. Las filas válidas se insertan; las con error se descartan.</p>',
        unsafe_allow_html=True,
    )

    archivo = st.file_uploader(
        "Seleccionar planilla .xlsx",
        type=["xlsx"],
        key=f"planilla_file_{st.session_state.get('planilla_file_reset', 0)}",
    )
    if archivo:
        st.info(f"Archivo seleccionado: {archivo.name} ({archivo.size} bytes)")

    if st.button("Cargar Solo Filas Válidas", type="primary", width='stretch', disabled=not archivo, key="planilla_cargar"):
        if archivo:
            try:
                contenido = archivo.getvalue()
                with get_db() as db:
                    res = planilla_svc.cargar_planilla(contenido, id_usuario)
                st.success(
                    f"Se guardaron {res.get('guardadas', 0)} de {res.get('total', 0)} filas. "
                    f"({res.get('reutilizadas', 0)} cliente(s) reutilizado(s) por teléfono existente)"
                )
                if res.get("errores", 0) > 0:
                    alert(f"{res['errores']} filas con error no se cargaron.", "warning")
                    if res.get("detalle_errores"):
                        for err in res["detalle_errores"]:
                            st.caption(err)
            except Exception as e:
                alert(str(e), "error")
    st.markdown('</div>', unsafe_allow_html=True)

    st.divider()

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    panel_title("Vista Previa de Columnas")
    st.markdown(
        '<p style="color:#a1a1aa; font-size:0.875rem; margin-bottom:1rem;">Las columnas del sistema (id_*, created_at, fecha_pago, fecha_generacion) van bloqueadas y no se validan.</p>',
        unsafe_allow_html=True,
    )
    st.code(
        "nombre, apellido, telefono, correo, instagram, sexo, edad, ciudad, medio_contacto, "
        "estilo, categoria, zona_cuerpo, tamano, monto_cotizado, estado_caja, observaciones, "
        "resultado_encuesta, fecha_cita, hora_bloque, tipo_pago, monto",
        language="text",
    )
    st.markdown('</div>', unsafe_allow_html=True)
