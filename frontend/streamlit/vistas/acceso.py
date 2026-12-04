import re
import base64
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from utils.session import login
from components.kpi_cards import alert

CORREO_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _logo_base64():
    """Lee logo_jumpa.png y devuelve su data URL en base64 para embeber en HTML."""
    logo_path = Path(__file__).resolve().parents[2] / "logo_jumpa.png"
    if not logo_path.exists():
        return None
    b64 = base64.b64encode(logo_path.read_bytes()).decode()
    return f"data:image/png;base64,{b64}"


def _fondo_base64():
    """Lee imagen.png y devuelve su data URL en base64 para embeber en HTML."""
    fondo_path = Path(__file__).resolve().parents[2] / "imagen.png"
    if not fondo_path.exists():
        return None
    b64 = base64.b64encode(fondo_path.read_bytes()).decode()
    return f"data:image/png;base64,{b64}"


def render():
    # JS para mover parámetros de recuperación del hash (#access_token=..., #type=recovery)
    # a la query string (?...) para que Streamlit los vea en st.query_params.
    hash_script = """
    <script>
    (function(){
        var hash = '';
        try {
            hash = window.parent.location.hash;
        } catch (error) {
            console.error('No se pudo leer el hash de recuperación de la ventana principal.', error);
        }
        if (!hash) {
            try {
                hash = window.location.hash;
            } catch (error) {
                console.error('No se pudo leer el hash de recuperación del iframe.', error);
            }
        }
        if (!hash) return;

        var params = new URLSearchParams(hash.replace(/^#/, ''));
        var hasRecovery = params.get('type') === 'recovery' || params.get('access_token') || params.get('token_hash') || params.get('code');
        if (!hasRecovery) return;

        try {
            var loc = window.parent.location;
            var newUrl = new URL(loc.href);
            ['type', 'access_token', 'token_hash', 'code', 'email'].forEach(function(key) {
                if (params.has(key)) newUrl.searchParams.set(key, params.get(key));
            });
            newUrl.hash = '';
            loc.replace(newUrl.toString());
        } catch (error) {
            console.error('No se pudieron trasladar los parámetros de recuperación a la URL.', error);
        }
    })();
    </script>
    """
    components.html(hash_script, width=1, height=1)

    logo_src = _logo_base64()
    fondo_src = _fondo_base64()
    logo_img = (
        f'<img src="{logo_src}" alt="Logo Juampa Tattoo" style="width:64px;height:64px;min-width:64px;min-height:64px;aspect-ratio:1 / 1;object-fit:contain;padding:6px;background:#ffffff;border-radius:14px;border:1px solid rgba(255,255,255,0.22);box-shadow:0 8px 22px rgba(0,0,0,0.32);display:block;">'
        if logo_src
        else '<div style="width:64px;height:64px;min-width:64px;min-height:64px;background:#ff2d55;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:1.15rem;color:#ffffff;font-weight:700;box-shadow:0 8px 22px rgba(0,0,0,0.32);">JT</div>'
    )

    from utils.auth import verificar_recuperacion, actualizar_clave_recuperacion

    if st.session_state.pop("_limpiar_claves_recuperacion", False):
        st.session_state.pop("recovery_nueva_password", None)
        st.session_state.pop("recovery_confirmar_password", None)

    query = st.query_params
    es_enlace_recuperacion = query.get("type") == "recovery"
    token_hash = query.get("token_hash") or st.session_state.get("recovery_token_hash", "")
    access_token = query.get("access_token") or st.session_state.get("recovery_access_token", "")
    recovery_code = query.get("code") or st.session_state.get("recovery_code", "")

    if es_enlace_recuperacion and (token_hash or access_token or recovery_code):
        st.session_state["modo_recuperacion"] = True
        if query.get("token_hash"):
            st.session_state["recovery_token_hash"] = query.get("token_hash")
        if query.get("access_token"):
            st.session_state["recovery_access_token"] = query.get("access_token")
        if query.get("code"):
            st.session_state["recovery_code"] = query.get("code")

    modo_recuperacion = (
        es_enlace_recuperacion
        and bool(token_hash or recovery_code or access_token)
    ) or st.session_state.get("modo_recuperacion", False)

    # CSS premium pantalla de acceso
    st.markdown(
        """
        <style>
        .stApp, [data-testid="stAppViewContainer"], .main, .block-container {
            max-width: 100% !important;
            width: 100% !important;
            padding: 0 !important;
            margin: 0 !important;
        }

        [data-testid="stHorizontalBlock"] {
            gap: 0 !important;
            align-items: stretch !important;
        }

        [data-testid="stHorizontalBlock"] > [data-testid="column"] {
            padding: 0 !important;
        }

        .login-brand {
            position: relative;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-height: 100vh;
            width: 100%;
            padding: 2.25rem 2.5rem;
            overflow: hidden;
            background: #171e27;
            box-sizing: border-box;
        }

        .login-brand::after {
            content: "";
            position: absolute;
            inset: 0;
            background: linear-gradient(180deg, rgba(15, 23, 42, 0.12) 0%, rgba(10, 14, 20, 0.42) 100%);
            pointer-events: none;
            z-index: 2;
        }

        .login-brand-content {
            position: relative;
            z-index: 20;
            width: 100%;
            height: 100%;
            min-height: calc(100vh - 4.5rem);
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }

        .login-brand-logo {
            display: inline-flex;
            align-items: center;
            gap: 0.85rem;
        }

        .login-brand-top {
            display: flex;
            align-items: center;
            gap: 0.85rem;
        }

        .login-brand-deco {
            height: 1px;
            background: rgba(255, 255, 255, 0.08);
            margin: 1rem 0;
            width: 100%;
        }

        .login-brand-name {
            font-size: 1.75rem;
            font-weight: 700;
            color: #ffffff;
            letter-spacing: -0.02em;
            line-height: 1.2;
        }

        .login-brand-sub {
            font-size: 0.75rem;
            font-weight: 600;
            color: #f8fafc !important;
            text-transform: uppercase;
            letter-spacing: 0.14em;
            margin-top: 0.2rem;
            text-shadow: 0 1px 4px rgba(0, 0, 0, 0.75);
        }

        .login-brand-bottom {
            margin-top: auto;
            padding: 1.25rem 1.5rem;
            border-radius: 14px;
            background: rgba(15, 23, 42, 0.65);
            border: 1px solid rgba(255, 255, 255, 0.1);
            max-width: 520px;
        }

        .login-brand-titular {
            font-size: clamp(1.5rem, 2.3vw, 2.1rem);
            font-weight: 800;
            color: #ffffff;
            line-height: 1.15;
            letter-spacing: -0.02em;
            margin-bottom: 0.6rem;
            text-shadow: 0 2px 8px rgba(0, 0, 0, 0.55);
        }

        .login-brand-subtitulo {
            font-size: 0.9rem;
            color: #e2e8f0;
            line-height: 1.45;
            text-shadow: 0 1px 4px rgba(0, 0, 0, 0.5);
        }

        .login-form-col {
            min-height: auto;
            width: 100%;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: flex-start;
            padding: 2rem 1rem 2rem;
            background: #1c252f;
            box-sizing: border-box;
        }

        .login-card {
            background: #232d38;
            border: 1px solid #3a4654;
            border-radius: 16px;
            padding: 24px 26px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.25);
            width: 100%;
            max-width: 440px;
            margin: 0 auto 1rem auto;
            box-sizing: border-box;
        }

        .login-card-logo {
            display: flex;
            align-items: center;
            gap: 0.85rem;
            margin-bottom: 0.5rem;
        }

        .login-card-title {
            font-size: 1.45rem;
            font-weight: 700;
            color: #ffffff;
            margin: 0;
        }

        .login-card-subtitle {
            font-size: 0.875rem;
            color: #b6c1ce;
            margin: 0;
        }

        .stTextInput, .stButton {
            max-width: 440px;
            margin-left: auto !important;
            margin-right: auto !important;
        }

        .stTextInput > label {
            color: #cbd5e1 !important;
            font-size: 0.75rem !important;
            font-weight: 600 !important;
            text-transform: uppercase !important;
        }

        .login-forgot {
            display: block;
            width: 100%;
            max-width: 440px;
            margin-left: auto !important;
            margin-right: auto !important;
            margin-top: 0.75rem;
            margin-bottom: 0.5rem;
            text-align: left;
        }

        .login-forgot a {
            color: #ff2d55;
            text-decoration: none;
            font-size: 0.875rem;
            display: inline-block;
        }

        @media (max-width: 900px) {
            [data-testid="stHorizontalBlock"] {
                flex-direction: column !important;
            }
            [data-testid="stHorizontalBlock"] > [data-testid="column"] {
                width: 100% !important;
                flex: 1 1 100% !important;
            }
            .login-brand {
                min-height: 320px;
                padding: 1.5rem 1.25rem;
            }
            .login-brand-content {
                min-height: 270px;
            }
            .login-form-col {
                min-height: auto;
                padding: 1.5rem 1rem 2rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    col_brand, col_form = st.columns([0.6, 0.4])

    fondo_style = (
        f' style="background-image: linear-gradient(90deg, rgba(11,11,11,0.76) 0%, rgba(11,11,11,0.30) 60%, rgba(11,11,11,0.65) 100%), url({fondo_src}); background-size: cover; background-position: center;"'
        if fondo_src
        else ""
    )

    with col_brand:
        st.markdown(
            f"""
            <div class="login-brand"{fondo_style}>
                <div class="login-brand-content">
                    <div class="login-brand-top">
                        <div class="login-brand-logo">
                            {logo_img}
                            <div>
                                <div class="login-brand-name">JUAMPA TATTOO</div>
                                <div class="login-brand-sub">HOME STUDIO · CHILE</div>
                            </div>
                        </div>
                    </div>
                    <div class="login-brand-bottom">
                        <div class="login-brand-titular">
                            <div class="login-brand-titular-line">Más foco en la tinta.</div>
                            <div class="login-brand-titular-line">Más orden en el estudio.</div>
                        </div>
                        <div class="login-brand-subtitulo">
                            <div>Cotizaciones, agenda y pagos.</div>
                            <div>Todo el trabajo del estudio en un mismo lugar.</div>
                        </div>
                        <div class="login-brand-deco"></div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_form:
        st.markdown(
            '<div class="login-form-col">',
            unsafe_allow_html=True,
        )

        if modo_recuperacion:
            st.markdown(
                """
                <div class="login-card">
                    <div class="login-card-logo">
        """ + logo_img + """
                        <div class="login-card-title">Restablecer contraseña</div>
                    </div>
                    <div class="login-card-subtitle">Ingresa tu nueva contraseña</div>
                """,
                unsafe_allow_html=True,
            )

            nueva_password = st.text_input("Nueva contraseña", type="password", key="recovery_nueva_password")
            confirmar_password = st.text_input("Confirmar nueva contraseña", type="password", key="recovery_confirmar_password")

            if st.button("Guardar nueva contraseña", key="btn_guardar_recuperacion", width='stretch', type="primary"):
                if not nueva_password or len(nueva_password) < 6:
                    alert("La contraseña debe tener al menos 6 caracteres.", "error")
                elif nueva_password != confirmar_password:
                    alert("Las contraseñas no coinciden.", "error")
                else:
                    token = access_token
                    if not token and token_hash:
                        verificado = verificar_recuperacion(token_hash)
                        if verificado and verificado.get("access_token"):
                            token = verificado["access_token"]
                            st.session_state["recovery_access_token"] = token
                        elif not recovery_code:
                            alert("No se pudo validar el enlace de recuperación. Solicita uno nuevo.", "error")
                    if not token and recovery_code:
                        alert(
                            "El enlace contiene un código PKCE, pero esta aplicación no dispone del "
                            "code_verifier necesario para intercambiarlo por un access_token. "
                            "Solicita un enlace compatible con token_hash o access_token.",
                            "error",
                        )
                    if token:
                        success, message = actualizar_clave_recuperacion(token, nueva_password)
                        if success:
                            for clave in ("type", "token_hash", "code", "access_token", "email"):
                                if clave in st.query_params:
                                    del st.query_params[clave]
                            st.session_state.pop("modo_recuperacion", None)
                            st.session_state.pop("recovery_token_hash", None)
                            st.session_state.pop("recovery_access_token", None)
                            st.session_state.pop("recovery_code", None)
                            st.session_state["_limpiar_claves_recuperacion"] = True
                            alert(
                                "<b>Contraseña actualizada con éxito.</b><br>"
                                "Ya puedes iniciar sesión con tu nueva clave.",
                                "success",
                            )
                            st.rerun()
                        else:
                            alert(
                                f"<b>No se pudo actualizar la contraseña.</b><br>{message}",
                                "error",
                            )
                    elif not token_hash and not recovery_code:
                        alert(
                            "El enlace de recuperación no incluye un token válido. Solicita uno nuevo.",
                            "error",
                        )

            st.markdown(
                """
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            with st.container():
                st.markdown(
                    """
                    <div class="login-card">
                        <div class="login-card-logo">
        """ + logo_img + """
                            <div class="login-card-title">Iniciar sesión</div>
                        </div>
                        <div class="login-card-subtitle">Ingresa tus credenciales para acceder al sistema</div>
                    """,
                    unsafe_allow_html=True,
                )

                correo = st.text_input("Correo electrónico", placeholder="usuario@dominio.cl", key="login_correo")
                password = st.text_input("Contraseña", type="password", key="login_password")

                if st.button("Ingresar al estudio", key="login_btn", width='stretch', type="primary"):
                    if not CORREO_REGEX.match(correo.strip()):
                        alert(
                            "<b>No pudimos iniciar sesión</b><br>"
                            "Correo inválido, ingresa un formato válido e intenta nuevamente.<br>"
                            "Ejemplo: juanitoperes@gmail.cl",
                            "error",
                        )
                    elif not password:
                        alert("<b>No pudimos iniciar sesión</b><br>Ingresa tu contraseña.", "error")
                    else:
                        from utils.auth import iniciar_sesion
                        usuario = iniciar_sesion(correo.strip(), password)
                        if usuario is None:
                            alert(
                                "<b>No pudimos iniciar sesión</b><br>"
                                "Correo o contraseña incorrectos. Revisa tus datos e intenta nuevamente.",
                                "error",
                            )
                        else:
                            login(usuario["token"], usuario["rol"], usuario.get("nombre"), usuario["id_usuario"])
                            st.session_state.user = usuario
                            st.session_state.page = "inicio"
                            st.rerun()

                st.markdown(
                    """
                    <div class="login-forgot">
                        <a href="#">¿Olvidaste tu contraseña?</a>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Botón para enviar enlace de recuperación (usa el correo del campo de login)
                if st.button("Enviar enlace de recuperación", key="btn_recovery", width='stretch'):
                    correo = st.session_state.get("login_correo", "").strip()
                    if not correo:
                        alert("<b>No pudimos enviar el enlace</b><br>Ingresa tu correo electrónico primero.", "error")
                    else:
                        from utils.auth import enviar_recuperacion_clave
                        success, message = enviar_recuperacion_clave(correo)
                        if success:
                            alert(message, "success")
                        else:
                            alert(message, "error")

                if st.button("Cancelar", key="login_cancel", width='stretch', type="secondary"):
                    st.session_state.access_token = None
                    st.session_state.user = None

                st.markdown(
                    """
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown(
            '</div>',
            unsafe_allow_html=True,
        )
