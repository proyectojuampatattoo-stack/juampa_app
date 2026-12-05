import re
import base64
from pathlib import Path

import streamlit as st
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
    logo_src = _logo_base64()
    fondo_src = _fondo_base64()
    logo_img = (
        f'<img src="{logo_src}" alt="Logo Juampa Tattoo" style="width:64px;height:64px;min-width:64px;min-height:64px;aspect-ratio:1 / 1;object-fit:contain;padding:6px;background:#ffffff;border-radius:14px;border:1px solid rgba(255,255,255,0.22);box-shadow:0 8px 22px rgba(0,0,0,0.32);display:block;">'
        if logo_src
        else '<div style="width:64px;height:64px;min-width:64px;min-height:64px;background:#ff2d55;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:1.15rem;color:#ffffff;font-weight:700;box-shadow:0 8px 22px rgba(0,0,0,0.32);">JT</div>'
    )

    # CSS premium pantalla de acceso
    st.markdown(
        """
        <style>
        .login-wrap {
            display: flex;
            min-height: 100vh;
            background: #171e27;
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
            background: #171e27;
        }

        /* Patrón de logos repetido - solo columna izquierda */
        .login-brand::before {
            content: "";
            position: absolute;
            inset: 0;
            background-color: rgba(255, 45, 85, 0.02);
            background-image:
                radial-gradient(circle at 15% 20%, rgba(255, 45, 85, 0.04) 0%, transparent 25%),
                radial-gradient(circle at 80% 40%, rgba(255, 45, 85, 0.03) 0%, transparent 25%),
                radial-gradient(circle at 30% 70%, rgba(255, 45, 85, 0.03) 0%, transparent 25%),
                radial-gradient(circle at 70% 85%, rgba(255, 45, 85, 0.02) 0%, transparent 25%);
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
                rgba(255, 45, 85, 0.12) 0%,
                rgba(255, 45, 85, 0.04) 35%,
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
            color: #a1a1aa;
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
            background: #1c252f;
        }

        .login-card {
            background: #232d38;
            border: 1px solid #3a4654;
            border-radius: 20px;
            padding: 32px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.28);
            width: 100%;
            max-width: 420px;
            position: relative;
            z-index: 20;
        }

        .login-card-logo {
            display: flex;
            align-items: center;
            gap: 0.9rem;
            margin-bottom: 1rem;
        }

        .login-card-title {
            font-size: 1.5rem;
            font-weight: 700;
            color: #ffffff;
            margin: 0 0 0.5rem 0;
        }

        .login-card-subtitle {
            font-size: 0.875rem;
            color: #b6c1ce;
            margin-bottom: 1.75rem;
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

        .stTextInput > div > div > input {
            background-color: #1c252f !important;
            border: 1px solid #465361 !important;
            border-radius: 8px !important;
            color: #ffffff !important;
            padding: 0.75rem 1rem !important;
            font-size: 0.875rem !important;
        }

        .stTextInput > div > div > input:focus {
            border-color: #ff2d55 !important;
            box-shadow: 0 0 0 2px rgba(255, 45, 85, 0.2) !important;
        }

        .stButton > button[kind="primary"] {
            background-color: #ff2d55 !important;
            color: #000000 !important;
            border: none !important;
            border-radius: 8px !important;
            padding: 0.75rem 1rem !important;
            font-size: 0.875rem !important;
            font-weight: 600 !important;
            width: 100% !important;
            margin-top: 0.5rem !important;
        }

        .stButton > button[kind="primary"]:hover {
            background-color: #ff4d6a !important;
        }

        .stButton > button[kind="secondary"] {
            background-color: transparent !important;
            color: #ff2d55 !important;
            border: 1px solid #ff2d55 !important;
            border-radius: 8px !important;
            padding: 0.625rem 1rem !important;
            font-size: 0.875rem !important;
            font-weight: 500 !important;
            width: 100% !important;
            margin-top: 0.75rem !important;
        }

        .stButton > button[kind="secondary"]:hover {
            background-color: rgba(255, 45, 85, 0.1) !important;
        }

        .login-forgot {
            margin-top: 1.25rem;
        }

        .login-forgot a {
            color: #ff2d55;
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
        @media (max-width: 768px) {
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
            color: #f5efe6;
            margin-bottom: 1rem;
        }

        .login-brand-titular-line {
            display: block;
        }

        .login-brand-subtitulo {
            font-size: 1rem;
            font-weight: 400;
            color: #c9c3ba;
            margin-bottom: 1rem;
        }

        .login-brand-deco {
            width: 56px;
            height: 3px;
            background-color: #c0392b;
            margin-top: 1rem;
        }

        @media (max-width: 768px) {
            .login-brand {
                min-height: 40vh;
            }
            .login-brand-titular {
                font-size: 2rem;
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
            """
            <div class="login-form-col">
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
                        <a href="#" style="color: #ff2d55; text-decoration: none; font-size: 0.875rem;">¿Olvidaste tu contraseña?</a>
                    </div>
                </div>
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
