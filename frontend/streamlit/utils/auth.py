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


def verificar_recuperacion(token_hash: str) -> dict | None:
    """Verifica un token_hash de recuperación de Supabase Auth.

    Llama a POST /auth/v1/verify con {"token_hash": token_hash, "type": "recovery"}.

    Devuelve {"access_token": str, "user": dict} o None si falla.
    """
    try:
        url = os.environ["SUPABASE_URL"]
        clave = os.environ["SUPABASE_ANON_KEY"]

        resp = requests.post(
            f"{url}/auth/v1/verify",
            headers={"apikey": clave, "Content-Type": "application/json"},
            json={"token_hash": token_hash, "type": "recovery"},
            timeout=10,
        )
        if resp.status_code != 200:
            return None
        data = resp.json()
        return {
            "access_token": data.get("access_token"),
            "user": data.get("user"),
        }
    except Exception:
        return None


def actualizar_clave_recuperacion(access_token: str, nueva_password: str) -> tuple[bool, str]:
    """Actualiza la contraseña del usuario usando el access_token de recuperación.

    Llama a PUT /auth/v1/user con {"password": nueva_password} y
    Authorization: Bearer <access_token>.

    Devuelve (True, mensaje) o (False, error_legible).
    """
    try:
        url = os.environ["SUPABASE_URL"]
        clave = os.environ["SUPABASE_ANON_KEY"]

        resp = requests.put(
            f"{url}/auth/v1/user",
            headers={
                "apikey": clave,
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
            json={"password": nueva_password},
            timeout=10,
        )
        if resp.status_code not in (200, 204):
            try:
                body = resp.json()
                error_msg = (
                    body.get("message")
                    or body.get("msg")
                    or body.get("error_description")
                    or body.get("error")
                    or str(resp.status_code)
                )
            except Exception:
                error_msg = str(resp.status_code)
            return False, error_msg
        return True, "Contraseña actualizada con éxito."
    except requests.exceptions.RequestException as e:
        return False, f"Error de conexión: {str(e)[:100]}"
    except Exception as e:
        return False, f"Error inesperado: {str(e)[:100]}"

