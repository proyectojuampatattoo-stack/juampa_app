import streamlit as st
from utils.db import get_db
from components.kpi_cards import alert, pagina_header
from theme import load_theme
from utils.formato import clp


def render():
    load_theme()

    if not st.session_state.get("access_token"):
        st.session_state.page = "acceso"
        st.rerun()

    user = st.session_state.get("user")
    if not user:
        alert("No se pudo determinar tu rol. Cierra sesión e ingresa de nuevo.", "warning")
        return

    id_cotizacion = st.session_state.get("cotizacion_seleccionada_id")
    if not id_cotizacion:
        alert("No se ha seleccionado ninguna cotización.", "warning")
        if st.button("Volver al listado", key="btn_volver_listado_cancelar", type="secondary"):
            st.session_state.page = "cotizacion"
            st.rerun()
        return

    try:
        with get_db() as db:
            with db.cursor() as cur:
                # Verificar que el tatuador solo pueda cancelar sus propias cotizaciones
                user = st.session_state.get("user")
                if user and user.get("rol") == "tatuador":
                    cur.execute(
                        "SELECT id_tatuador FROM public.cotizaciones WHERE id_cotizacion = %s",
                        (id_cotizacion,),
                    )
                    cot_tatuador = cur.fetchone()
                    if not cot_tatuador or cot_tatuador["id_tatuador"] != user.get("id_usuario"):
                        alert("No tienes permiso para cancelar esta cotización.", "error")
                        st.session_state.page = "cotizacion_detalle"
                        st.rerun()
                        return
                cur.execute(
                    """
                    SELECT c.estado_caja, c.monto_cotizado,
                           cli.nombre AS cliente_nombre, cli.apellido AS cliente_apellido
                    FROM public.cotizaciones c
                    LEFT JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
                    WHERE c.id_cotizacion = %s
                    """,
                    (id_cotizacion,),
                )
                fila = cur.fetchone()
    except Exception as e:
        alert(str(e), "error")
        return

    if not fila:
        alert("Cotización no encontrada.", "error")
        if st.button("Volver al listado", key="btn_volver_listado_cancelar2", type="secondary"):
            st.session_state.page = "cotizacion"
            st.rerun()
        return

    estado_actual = fila.get("estado_caja") or "—"
    nombre_cliente = f"{fila.get('cliente_nombre') or ''} {fila.get('cliente_apellido') or ''}".strip() or "Sin cliente"
    monto = fila.get("monto_cotizado") or 0

    pagina_header("Cancelar Cotización")

    st.markdown(
        f"""
        <div class="premium-form-card">
            <div class="premium-form-header">
                <div class="premium-form-title">Confirmar Cancelación</div>
            </div>
            <div class="premium-card-body">
                <div style="margin-bottom:1rem;">
                    <div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Cotización</div>
                    <div style="color:#ffffff;font-weight:600;">{str(id_cotizacion)[:8]}...</div>
                </div>
                <div style="margin-bottom:1rem;">
                    <div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Cliente</div>
                    <div style="color:#ffffff;font-weight:600;">{nombre_cliente}</div>
                </div>
                <div style="margin-bottom:1rem;">
                    <div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Monto cotizado</div>
                    <div style="color:#ffffff;font-weight:600;">{clp(monto)}</div>
                </div>
                <div style="margin-bottom:1rem;">
                    <div style="color:#a1a1aa;font-size:0.75rem;text-transform:uppercase;">Estado actual</div>
                    <div style="color:#e50914;font-weight:600;">{estado_actual}</div>
                </div>
                <div style="color:#e50914;font-size:0.875rem;">
                    <b>Advertencia:</b> Al cancelar, el estado cambiará a <b>Cancelado</b> y no se podrán registrar nuevos pagos ni citas sobre esta cotización.
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_conf, col_volver = st.columns(2)
    with col_conf:
        if st.button("Confirmar Cancelación", key="btn_confirmar_cancelar", type="primary", width='stretch'):
            try:
                with get_db() as db:
                    with db.cursor() as cur:
                        cur.execute(
                            "UPDATE public.cotizaciones SET estado_caja = 'Cancelado' WHERE id_cotizacion = %s RETURNING *",
                            (id_cotizacion,),
                        )
                        db.commit()
                st.success("Cotización cancelada correctamente")
                st.session_state.page = "cotizacion_detalle"
                st.rerun()
            except Exception as e:
                alert(str(e), "error")
    with col_volver:
        if st.button("Volver al Detalle", key="btn_volver_detalle_cancelar", type="secondary", width='stretch'):
            st.session_state.page = "cotizacion_detalle"
            st.rerun()


if __name__ == "__main__":
    render()
