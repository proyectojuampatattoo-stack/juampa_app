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

def _configuracion_supabase_auth() -> tuple[str, str]:
    url = os.environ.get("SUPABASE_URL")
    clave = os.environ.get("SUPABASE_ANON_KEY")
    if not url or not clave:
        raise ValueError("Falta configurar SUPABASE_URL o SUPABASE_ANON_KEY.")
    return url.rstrip("/"), clave


def _detalle_error_auth(resp) -> str:
    """Extrae un mensaje de error legible en español de Supabase Auth.
    Nunca devuelve un código numérico crudo si no hay texto descriptivo."""
    try:
        body = resp.json()
    except ValueError:
        body = None

    if isinstance(body, dict):
        for campo in ("msg", "error_description", "message", "error"):
            valor = body.get(campo)
            if valor:
                detalle = str(valor).strip()
                if detalle:
                    return detalle

    texto = (resp.text or "").strip()[:300]
    if texto:
        return texto
    return "Respuesta sin detalle de Supabase Auth"


def enviar_recuperacion_clave(correo: str) -> tuple[bool, str]:
    """Envía un enlace de recuperación mediante Supabase Auth."""
    try:
        url, clave = _configuracion_supabase_auth()
        resp = requests.post(
            f"{url}/auth/v1/recover",
            headers={"apikey": clave, "Content-Type": "application/json"},
            json={"email": correo},
            timeout=10,
        )
    except requests.exceptions.RequestException as e:
        return False, f"Error de conexión con Supabase Auth: {str(e)[:160]}"
    except ValueError as e:
        return False, str(e)

    if resp.status_code not in (200, 201, 204):
        detalle = _detalle_error_auth(resp)
        return False, f"Supabase Auth respondió ({resp.status_code}): {detalle}"
    return True, "Se ha enviado un enlace de recuperación a tu correo."


def verificar_recuperacion(token_hash: str) -> dict:
    """Canjea un token_hash de recuperación por el access_token de Supabase."""
    url, clave = _configuracion_supabase_auth()
    try:
        resp = requests.post(
            f"{url}/auth/v1/verify",
            headers={"apikey": clave, "Content-Type": "application/json"},
            json={"token_hash": token_hash, "type": "recovery"},
            timeout=10,
        )
    except requests.exceptions.RequestException as e:
        raise ValueError(f"Error de conexión con Supabase Auth: {str(e)[:160]}") from e

    if resp.status_code != 200:
        detalle = _detalle_error_auth(resp)
        raise ValueError(f"No se pudo validar el enlace ({resp.status_code}): {detalle}")

    try:
        data = resp.json()
    except ValueError as e:
        raise ValueError("Supabase Auth devolvió una respuesta inválida al validar el enlace.") from e

    access_token = data.get("access_token") if isinstance(data, dict) else None
    if not access_token:
        raise ValueError("Supabase Auth no devolvió un token de acceso para recuperación.")
    return {"access_token": access_token, "user": data.get("user")}


def actualizar_clave_recuperacion(
    access_token: str, nueva_password: str
) -> tuple[bool, str]:
    """Actualiza la contraseña usando el access_token de recuperación."""
    try:
        url, clave = _configuracion_supabase_auth()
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
    except requests.exceptions.RequestException as e:
        return False, f"Error de conexión con Supabase Auth: {str(e)[:160]}"
    except ValueError as e:
        return False, str(e)

    if resp.status_code not in (200, 204):
        detalle = _detalle_error_auth(resp)
        return False, f"No se pudo actualizar la contraseña ({resp.status_code}): {detalle}"
    return True, "Contraseña actualizada con éxito."

