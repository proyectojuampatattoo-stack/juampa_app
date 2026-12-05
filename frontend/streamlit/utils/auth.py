"""Inicio de sesión con Supabase Auth.

Ubicación: frontend/streamlit/utils/auth.py

1) Verifica correo y contraseña contra Supabase Auth.
2) Lee nombre, rol y activo desde public.usuarios (por correo).

Requiere en backend/.env:
    SUPABASE_URL=https://qsevywiiemqgrpmkgrtj.supabase.co
    SUPABASE_ANON_KEY=<clave "anon public" de Project Settings > API>
"""
import os

import requests

from utils.db import get_db  # también carga el .env


def iniciar_sesion(correo: str, password: str) -> dict | None:
    """Devuelve {'id_usuario', 'nombre', 'rol', 'token'} o None si falla."""
    url = os.environ["SUPABASE_URL"]
    clave = os.environ["SUPABASE_ANON_KEY"]

    resp = requests.post(
        f"{url}/auth/v1/token?grant_type=password",
        headers={"apikey": clave, "Content-Type": "application/json"},
        json={"email": correo, "password": password},
        timeout=10,
    )
    if resp.status_code != 200:
        return None
    token = resp.json()["access_token"]

    with get_db() as db, db.cursor() as cur:
        cur.execute(
            "SELECT id_usuario, nombre, rol, activo, correo FROM usuarios WHERE correo = %s",
            (correo,),
        )
        usuario = cur.fetchone()

    if not usuario or not usuario["activo"]:
        return None

    return {
        "id_usuario": str(usuario["id_usuario"]),
        "nombre": usuario["nombre"],
        "rol": usuario["rol"],
        "correo": usuario["correo"],
        "token": token,
    }

def enviar_recuperacion_clave(correo: str) -> tuple[bool, str]:
    """Envía enlace de recuperación de clave a Supabase Auth.

    Devuelve (True, mensaje) o (False, error_legible).
    Usa SUPABASE_URL y SUPABASE_ANON_KEY ya configurados.
    """
    try:
        url = os.environ["SUPABASE_URL"]
        clave = os.environ["SUPABASE_ANON_KEY"]

        resp = requests.post(
            f"{url}/auth/v1/recover",
            headers={"apikey": clave},
            json={"email": correo},
            timeout=10,
        )
        if resp.status_code not in (200, 201, 204):
            try:
                body = resp.json()
                # Try multiple possible keys for the error message
                error_msg = (
                    body.get("message")
                    or body.get("msg")
                    or body.get("error_description")
                    or body.get("error")
                    or str(resp.status_code)
                )
                # Spanish-friendly error mapping
                error_map = {
                    "400": "Correo inválido o formato incorrecto",
                    "403": "Acceso denegado - revisa tus credenciales",
                    "429": "Demasiados intentos, intenta más tarde",
                    "default": "Error al enviar el enlace",
                }
                error_msg = error_map.get(error_msg, error_msg)
            except Exception:
                error_msg = "Error al procesar la respuesta"
            return False, error_msg
        return True, "Se ha enviado un enlace de recuperación a tu correo."
    except requests.exceptions.RequestException as e:
        return False, f"Error de conexión: {str(e)[:100]}"
    except Exception as e:
        return False, f"Error inesperado: {str(e)[:100]}"

