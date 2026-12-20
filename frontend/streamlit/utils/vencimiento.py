"""Ejecución automática de vencimiento de cotizaciones.

Solo el dueño puede cancelar cotizaciones sin pago ni movimiento por 30 días.
Se ejecuta una sola vez por sesión de Streamlit.
"""


def ejecutar_vencimiento_si_corresponde(session_state, get_db_func, user):
    """Ejecuta el vencimiento automático de cotizaciones si corresponde.

    Args:
        session_state: objeto st.session_state.
        get_db_func: función contexto que devuelve una conexión a BD (ej. utils.db.get_db).
        user: dict con al menos las claves 'rol' e 'id_usuario'.

    Returns:
        int: cantidad de cotizaciones canceladas (0 si no corresponde o falló).
    """
    if user.get("rol") != "dueno":
        return 0
    if session_state.get("_vencimiento_ejecutado"):
        return 0

    from app.services import cotizaciones as cotizaciones_svc

    try:
        with get_db_func() as db:
            res = cotizaciones_svc.vencer_cotizaciones(db, user)
        session_state["_vencimiento_ejecutado"] = True
        return res.get("vencidas", 0)
    except Exception:
        session_state["_vencimiento_ejecutado"] = True
        return 0
