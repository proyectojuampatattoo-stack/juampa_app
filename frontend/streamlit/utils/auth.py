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
            "SELECT id_usuario, nombre, rol, activo FROM usuarios WHERE correo = %s",
            (correo,),
        )
        usuario = cur.fetchone()

    if not usuario or not usuario["activo"]:
        return None

    return {
        "id_usuario": str(usuario["id_usuario"]),
        "nombre": usuario["nombre"],
        "rol": usuario["rol"],
        "token": token,
    }
