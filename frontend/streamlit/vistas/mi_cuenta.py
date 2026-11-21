import streamlit as st
import requests
from utils.db import get_db
from components.kpi_cards import alert, estado_badge, metrica_card, pagina_header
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

    st.title("Mi cuenta")
    st.markdown(f"**Rol:** {user.get('rol').upper()}  ·  **Usuario:** {user.get('nombre', '—')}")

    # --- Cambio de clave ---
    st.markdown("### Cambiar clave de acceso")

    with st.form(key="form_cambiar_clave", clear_on_submit=False):
        clave_actual = st.text_input("Clave actual", type="password", placeholder="Escribe tu clave actual")
        nueva_clave = st.text_input("Nueva clave", type="password", placeholder="Mínimo 8 caracteres", max_chars=50)
        confirmar_clave = st.text_input("Confirmar nueva clave", type="password", placeholder="Confirma la nueva clave")

        submit = form_submit_button("Actualizar clave")

    if submit:
        # Validaciones básicas
        if not clave_actual or not nueva_clave:
            alert("Por favor completa todos los campos.", "error")
        elif len(nueva_clave) < 8:
            alert("La nueva clave debe tener al menos 8 caracteres.", "error")
        elif nueva_clave != confirmar_clave:
            alert("Las claves no coinciden.", "error")
        else:
            # Paso 1: Verificar clave actual contra Supabase Auth
            try:
                url_auth = st.session_state.get("SUPABASE_URL", "https://qsevywiiemqgrpmkgrtj.supabase.co")
                headers = {
                    "apikey": st.session_state.get("SUPABASE_ANON_KEY", ""),
                    "Content-Type": "application/json",
                }
                payload = {"email": user.get("correo"), "password": clave_actual}
                resp = requests.post(
                    f"{url_auth}/auth/v1/token?grant_type=password",
                    headers=headers,
                    json=payload,
                    timeout=10,
                )

                if resp.status_code != 200:
                    error_msg = resp.json().get("error", {}).get("message", "Clave actual incorrecta")
                    alert(error_msg, "error")
                else:
                    # Paso 2: Cambiar la clave usando PUT /auth/v1/user con el access_token de sesión
                    access_token = st.session_state.get("access_token")
                    if not access_token:
                        alert("No hay token de sesión activo.", "error")
                    else:
                        headers_change = {
                            "Authorization": f"Bearer {access_token}",
                            "apikey": st.session_state.get("SUPABASE_ANON_KEY", ""),
                            "Content-Type": "application/json",
                        }
                        payload_change = {"password": nueva_clave}
                        resp_change = requests.put(
                            f"{url_auth}/auth/v1/user",
                            headers=headers_change,
                            json=payload_change,
                            timeout=10,
                        )

                        if resp_change.status_code == 200:
                            alert("¡Clave actualizada con éxito!", "success")
                            # Forzar renovación de sesión para que el nuevo token surta efecto
                            st.session_state.access_token = resp_change.json().get("access_token", access_token)
                        else:
                            error_detail = resp_change.json().get("error", {}).get("message", "Error desconocido")
                            alert(error_detail, "error")

            except Exception as e:
                alert(f"Error inesperado: {str(e)}", "error")

    # --- Información de la cuenta ---
    st.markdown("---")
    st.subheader("Información de la cuenta")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**Nombre:** {user.get('nombre', '—')}")
        st.markdown(f"**Correo:** {user.get('correo', '—')}")
        st.markdown(f"**Rol:** {user.get('rol', '—').upper()}")
    with col2:
        st.markdown(f"**ID usuario:** {user.get('id_usuario', '—')}")
        # No mostramos la clave ni el token por seguridad


def form_submit_button(label):
    """Botón personalizado para el formulario."""
    st.form_submit_button(label, use_container_width=True)