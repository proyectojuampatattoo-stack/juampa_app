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
    components.html(
        """
        <script>
        (function () {
            var hash = "";
            try {
                hash = window.parent.location.hash || "";
            } catch (error) {
                console.error("No se pudo leer el hash de la ventana principal.", error);
            }
            if (!hash) {
                try {
                    hash = window.location.hash || "";
                } catch (error) {
                    console.error("No se pudo leer el hash de este componente.", error);
                }
            }
            if (!hash) return;

            var params = new URLSearchParams(hash.replace(/^#/, ""));
            var keys = ["type", "access_token", "token_hash", "code", "email"];
            if (!keys.some(function (key) { return params.has(key); })) return;

            try {
                var location = window.parent.location;
                var newUrl = new URL(location.href);
                keys.forEach(function (key) {
                    if (params.has(key)) newUrl.searchParams.set(key, params.get(key));
                });
                newUrl.hash = "";
                location.replace(newUrl.toString());
            } catch (error) {
                console.error("No se pudieron trasladar los parámetros de recuperación a la URL principal.", error);
                try {
                    var ownUrl = new URL(window.location.href);
                    keys.forEach(function (key) {
                        if (params.has(key)) ownUrl.searchParams.set(key, params.get(key));
                    });
                    ownUrl.hash = "";
                    window.location.replace(ownUrl.toString());
                } catch (fallbackError) {
                    console.error("Tampoco se pudieron trasladar los parámetros en este componente.", fallbackError);
                }
            }
        })();
        </script>
        """,
        width=1,
        height=1,
    )

    if st.session_state.pop("_limpiar_claves_recuperacion", False):
        st.session_state.pop("recovery_nueva_password", None)
        st.session_state.pop("recovery_confirmar_password", None)
    if st.session_state.pop("_recovery_success", False):
        alert(
            "<b>Contraseña actualizada con éxito.</b><br>"
            "Ya puedes iniciar sesión con tu nueva clave.",
            "success",
        )

    query = st.query_params
    for parametro, clave_estado in (
        ("token_hash", "recovery_token_hash"),
        ("access_token", "recovery_access_token"),
        ("code", "recovery_code"),
    ):
        valor = query.get(parametro)
        if valor:
            st.session_state[clave_estado] = valor

    token_hash = query.get("token_hash") or st.session_state.get("recovery_token_hash", "")
    access_token = query.get("access_token") or st.session_state.get("recovery_access_token", "")
    recovery_code = query.get("code") or st.session_state.get("recovery_code", "")
    modo_recuperacion = (
        query.get("type") == "recovery"
        or bool(token_hash or access_token or recovery_code)
        or st.session_state.get("modo_recuperacion", False)
    )
    if modo_recuperacion:
        st.session_state["modo_recuperacion"] = True

    logo_src = _logo_base64()
    fondo_src = _fondo_base64()
    logo_img = (
        f'<img src="{logo_src}" alt="Logo Juampa Tattoo" style="box-sizing:border-box;width:64px;height:64px;min-width:64px;min-height:64px;aspect-ratio:1 / 1;object-fit:contain;padding:6px;background:#ffffff;border-radius:12px;border:1px solid rgba(255,255,255,0.22);box-shadow:0 8px 22px rgba(0,0,0,0.32);display:block;">'
        if logo_src
        else '<div style="box-sizing:border-box;width:64px;height:64px;min-width:64px;min-height:64px;aspect-ratio:1 / 1;object-fit:contain;padding:6px;background:var(--accent-color);border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:1.15rem;color:var(--accent-text);font-weight:700;box-shadow:0 8px 22px rgba(0,0,0,0.32);">JT</div>'
    )

    # CSS premium pantalla de acceso
    st.markdown(
        """
        <style>
        .login-wrap {
            display: flex;
            min-height: 100vh;
            background: var(--app-bg);
            font-family: 'Inter', sans-serif;
        }

        .login-brand {
            flex: 0.6;
            position: relative;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            align-items: flex-start;
            text-align: left;
            min-height: 100vh;
            padding: 3rem 3rem 4rem 3rem;
            overflow: hidden;
            background: var(--app-bg);
        }

        /* Patrón de logos repetido - solo columna izquierda */
        .login-brand::before {
            content: "";
            position: absolute;
            inset: 0;
            background-color: rgba(255, 46, 84, 0.02);
            background-image:
                radial-gradient(circle at 15% 20%, rgba(255, 46, 84, 0.04) 0%, transparent 25%),
                radial-gradient(circle at 80% 40%, rgba(255, 46, 84, 0.03) 0%, transparent 25%),
                radial-gradient(circle at 30% 70%, rgba(255, 46, 84, 0.03) 0%, transparent 25%),
                radial-gradient(circle at 70% 85%, rgba(255, 46, 84, 0.02) 0%, transparent 25%);
            pointer-events: none;
            z-index: 1;
        }

        /* Glow rojo corporativo suave */
        .login-brand::after {
            content: "";
            position: absolute;
            top: -30%;
            left: -20%;
            width: 140%;
            height: 160%;
            background: radial-gradient(
                circle at 40% 35%,
                rgba(255, 46, 84, 0.12) 0%,
                rgba(255, 46, 84, 0.04) 35%,
                transparent 60%
            );
            pointer-events: none;
            z-index: 2;
            filter: blur(50px);
        }

        .login-brand-content {
            position: relative;
            z-index: 20;
            max-width: 520px;
        }

        .login-brand-logo {
            display: inline-flex;
            align-items: center;
            gap: 0.95rem;
            margin-bottom: 1.75rem;
        }

        .login-brand-name {
            font-size: 1.875rem;
            font-weight: 700;
            color: #ffffff;
            letter-spacing: -0.02em;
            line-height: 1.2;
        }

        .login-brand-sub {
            font-size: 0.75rem;
            font-weight: 600;
            color: #F8FAFC !important;
            text-transform: uppercase;
            letter-spacing: 0.14em;
            margin-top: 0.25rem;
            margin-bottom: 0;
            text-shadow: 0 1px 4px rgba(0,0,0,0.75);
        }

        .login-brand-titles {
            font-size: 1.125rem;
            font-weight: 600;
            color: #ffffff;
            margin: 1.5rem 0 0.5rem 0;
        }

        .login-brand-text {
            font-size: 0.875rem;
            color: var(--text-muted);
            line-height: 1.6;
            margin-bottom: 0.5rem;
        }

        /* Columna derecha - formulario */
        .login-form-col {
            flex: 0.4;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 2rem;
            background: var(--surface);
        }

        .login-card {
            background: var(--surface-raised);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 32px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
            width: 100%;
            max-width: 420px;
            position: relative;
            z-index: 20;
        }

        .login-card-logo {
            display: flex;
            align-items: center;
            flex: 0 0 auto;
            margin-bottom: 0;
        }

        .login-card-header {
            display: flex;
            align-items: center;
            gap: 0.9rem;
            margin-bottom: 1.5rem;
        }

        .login-card-copy {
            min-width: 0;
        }

        .login-card-title {
            font-size: 1.5rem;
            font-weight: 700;
            color: #ffffff;
            line-height: 1.2;
            margin: 0 0 0.35rem 0;
        }

        .login-card-subtitle {
            font-size: 0.875rem;
            color: #b6c1ce;
            line-height: 1.45;
            margin: 0;
        }

        .stTextInput > label {
            color: #b6c1ce !important;
            font-size: 0.75rem !important;
            font-weight: 500 !important;
            text-transform: uppercase !important;
            letter-spacing: 0.05em !important;
            margin-bottom: 0.5rem !important;
            display: block !important;
        }

        .stTextInput > div > div > input,
        .stTextInput > div > div > input:hover,
        .stTextInput > div > div > input:focus,
        .stTextInput > div > div > input:active {
            background-color: var(--input-bg) !important;
            border: 1px solid var(--border-color) !important;
            border-radius: 8px !important;
            color: #F8FAFC !important;
            -webkit-text-fill-color: #F8FAFC !important;
            caret-color: var(--accent-color) !important;
            padding: 0.75rem 1rem !important;
            font-size: 0.875rem !important;
        }

        .stTextInput > div > div > input:focus {
            border-color: var(--accent-color) !important;
            box-shadow: 0 0 0 2px var(--focus-ring) !important;
        }

        .stButton > button[kind="primary"] {
            background-color: var(--accent-color) !important;
            color: var(--accent-text) !important;
            border: 1px solid var(--accent-color) !important;
            border-radius: 8px !important;
            padding: 0.75rem 1rem !important;
            font-size: 0.875rem !important;
            font-weight: 600 !important;
            width: 100% !important;
            margin-top: 0.5rem !important;
        }

        .stButton > button[kind="primary"]:hover {
            filter: brightness(1.08) !important;
        }

        .stButton > button[kind="secondary"] {
            background-color: var(--surface-raised) !important;
            color: var(--text-primary) !important;
            border: 1px solid var(--border-color) !important;
            border-radius: 8px !important;
            padding: 0.625rem 1rem !important;
            font-size: 0.875rem !important;
            font-weight: 500 !important;
            width: 100% !important;
            margin-top: 0.75rem !important;
        }

        .stButton > button[kind="secondary"]:hover {
            background-color: var(--surface) !important;
            border-color: var(--accent-color) !important;
        }

        .login-forgot {
            margin-top: 1.25rem;
        }

        .login-forgot a {
            color: var(--accent-color);
            text-decoration: none;
            font-size: 0.875rem;
        }

        .login-forgot a:hover {
            text-decoration: underline;
        }

        /* Ocultar elementos de streamlit */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header {visibility: hidden;}
        .stDeployButton {visibility: hidden;}

        /* Responsive */
        @media (max-width: 900px) {
            .login-wrap {
                flex-direction: column;
            }
            .login-brand {
                flex: 1;
                padding: 2rem 1.5rem;
                min-height: 35vh;
            }
            .login-brand-content {
                max-width: 100%;
            }
            .login-form-col {
                flex: 1;
                padding: 2rem 1rem;
            }
            .login-card {
                max-width: 100%;
            }
        }

        .login-brand-content {
            max-width: 100%;
            width: 100%;
        }

        .login-brand-top {
            display: flex;
            align-items: center;
            gap: 1rem;
            margin-bottom: auto;
        }

        .login-brand-bottom {
            margin-top: auto;
        }

        .login-brand-titular {
            font-size: 3.25rem;
            font-weight: 800;
            line-height: 1.05;
            color: var(--text-primary);
            margin-bottom: 1rem;
        }

        .login-brand-titular-line {
            display: block;
        }

        .login-brand-subtitulo {
            font-size: 1rem;
            font-weight: 400;
            color: var(--text-muted);
            margin-bottom: 1rem;
        }

        .login-brand-deco {
            width: 56px;
            height: 3px;
            background-color: var(--accent-color);
            margin-top: 1rem;
        }

        @media (max-width: 900px) {
            .login-brand {
                min-height: 40vh;
            }
            .login-brand-titular {
                font-size: 2rem;
            }
        }

        @media (max-width: 640px) {
            .login-brand {
                min-height: 32vh;
                padding: 1.5rem 1rem;
            }
            .login-brand-logo {
                gap: 0.65rem;
                margin-bottom: 1.25rem;
            }
            .login-brand-name {
                font-size: 1.5rem;
            }
            .login-brand-titular {
                font-size: 1.6rem;
            }
            .login-brand-subtitulo {
                font-size: 0.9rem;
            }
            .login-form-col {
                padding: 1.25rem 0.75rem;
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

    with col_form, st.container(border=True):
        st.markdown(
            f"""
            <div class="login-card-header">
                <div class="login-card-logo">{logo_img}</div>
                <div class="login-card-copy">
                    <div class="login-card-title">
                        {"Restablecer contraseña" if modo_recuperacion else "Iniciar sesión"}
                    </div>
                    <div class="login-card-subtitle">
                        {"Ingresa y confirma tu nueva contraseña" if modo_recuperacion else "Ingresa tus credenciales para acceder al sistema"}
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if modo_recuperacion:
            from utils.auth import actualizar_clave_recuperacion, verificar_recuperacion

            if recovery_code and not access_token and not token_hash:
                alert(
                    "Este enlace usa flujo PKCE y requiere un code_verifier que esta aplicación no tiene. "
                    "Solicita un enlace compatible con token_hash o access_token.",
                    "warning",
                )
            elif not access_token and not token_hash:
                alert(
                    "El enlace de recuperación no incluye un token válido. Solicita uno nuevo.",
                    "warning",
                )

            nueva_password = st.text_input(
                "Nueva contraseña",
                type="password",
                key="recovery_nueva_password",
            )
            confirmar_password = st.text_input(
                "Confirmar nueva contraseña",
                type="password",
                key="recovery_confirmar_password",
            )

            if st.button("Guardar nueva contraseña", key="btn_guardar_recovery", width="stretch", type="primary"):
                if not nueva_password or not confirmar_password:
                    alert("Completa ambos campos de contraseña.", "error")
                elif len(nueva_password) < 6:
                    alert("La contraseña debe tener al menos 6 caracteres.", "error")
                elif nueva_password != confirmar_password:
                    alert("Las contraseñas no coinciden.", "error")
                else:
                    token = access_token
                    if not token and token_hash:
                        try:
                            verificado = verificar_recuperacion(token_hash)
                            token = verificado["access_token"]
                            st.session_state["recovery_access_token"] = token
                        except ValueError as e:
                            alert(str(e), "error")
                            for parametro in (
                                "type",
                                "token_hash",
                                "code",
                                "access_token",
                                "email",
                            ):
                                if parametro in st.query_params:
                                    del st.query_params[parametro]
                            for clave_estado in (
                                "modo_recuperacion",
                                "recovery_token_hash",
                                "recovery_access_token",
                                "recovery_code",
                            ):
                                st.session_state.pop(clave_estado, None)
                    if token:
                        success, message = actualizar_clave_recuperacion(token, nueva_password)
                        if success:
                            for parametro in ("type", "token_hash", "code", "access_token", "email"):
                                if parametro in st.query_params:
                                    del st.query_params[parametro]
                            for clave_estado in (
                                "modo_recuperacion",
                                "recovery_token_hash",
                                "recovery_access_token",
                                "recovery_code",
                            ):
                                st.session_state.pop(clave_estado, None)
                            st.session_state["_limpiar_claves_recuperacion"] = True
                            st.session_state["_recovery_success"] = True
                            st.rerun()
                        else:
                            alert(f"<b>No se pudo actualizar la contraseña.</b><br>{message}", "error")
        else:
            correo = st.text_input(
                "Correo electrónico",
                placeholder="usuario@dominio.cl",
                key="login_correo",
            )
            password = st.text_input("Contraseña", type="password", key="login_password")

            if st.button("Ingresar al estudio", key="login_btn", width="stretch", type="primary"):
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
                    <span style="color: var(--accent-color); font-size: 0.875rem;">¿Olvidaste tu contraseña?</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if st.button("Enviar enlace de recuperación", key="btn_recovery", width="stretch"):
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

            if st.button("Cancelar", key="login_cancel", width="stretch", type="secondary"):
                st.session_state.access_token = None
                st.session_state.user = None
                for parametro in (
                    "type",
                    "token_hash",
                    "code",
                    "access_token",
                    "email",
                ):
                    if parametro in st.query_params:
                        del st.query_params[parametro]
                for clave_estado in (
                    "modo_recuperacion",
                    "recovery_token_hash",
                    "recovery_access_token",
                    "recovery_code",
                ):
                    st.session_state.pop(clave_estado, None)
