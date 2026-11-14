"""Conexión directa a Supabase para Streamlit (sin FastAPI).

Ubicación: frontend/streamlit/utils/db.py

Reutiliza los servicios de backend/app/services: son funciones normales
que reciben (db, current_user), así que Streamlit las puede llamar directo.
"""
import os
import sys
from contextlib import contextmanager
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

RAIZ = Path(__file__).resolve().parents[3]  # carpeta juampa_app/
BACKEND = RAIZ / "backend"

# Variables de entorno (SUPABASE_DB_URL, SUPABASE_URL, SUPABASE_ANON_KEY)
load_dotenv(BACKEND / ".env")

# Permite hacer: from app.services import cotizaciones
if str(BACKEND) not in sys.path:
    sys.path.append(str(BACKEND))


@contextmanager
def get_db():
    """Abre una conexión, confirma los cambios al terminar y la cierra.

    Uso:
        with get_db() as db:
            datos = servicio.funcion(db, usuario)

    El commit automático evita perder inserciones: varios servicios
    hacen `return` antes de su propio `db.commit()`.
    """
    conn = psycopg.connect(os.environ["SUPABASE_DB_URL"], row_factory=dict_row)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
