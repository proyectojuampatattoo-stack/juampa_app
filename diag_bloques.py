"""diag_bloques.py - Compara los bloques libres que calcula la app con los que dice la base.
Solo lectura: no guarda ningún cambio.

Uso (desde la raíz de juampa_app, con el .venv activo):
    python diag_bloques.py
"""
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

RAIZ = Path(__file__).resolve().parent
sys.path[:0] = [str(RAIZ / "backend")]
load_dotenv(RAIZ / "backend" / ".env")

from app.services.citas import obtener_bloques_libres  # noqa: E402

BLOQUES = ["10:00", "13:00", "16:00", "18:00"]
PREFIJOS = ["3b91e27e", "b85cb43e"]  # pia cortes y prueba dos


def libres_segun_base(cur, fecha, id_tatuador):
    libres = []
    for bloque in BLOQUES:
        cur.execute(
            "SELECT public.fn_bloque_disponible(%s, %s::time, %s) AS ok",
            (fecha, bloque, id_tatuador),
        )
        if cur.fetchone()["ok"]:
            libres.append(bloque)
    return libres


def main():
    ahora = datetime.now(ZoneInfo("America/Santiago"))
    print(f"Ahora (Chile): {ahora:%Y-%m-%d %H:%M}")
    print("Nota: hoy la app descarta bloques que ya pasaron; esa diferencia es normal.")

    conn = psycopg.connect(os.environ["SUPABASE_DB_URL"], row_factory=dict_row, connect_timeout=10)
    conn.read_only = True
    cur = conn.cursor()
    try:
        for prefijo in PREFIJOS:
            cur.execute(
                """
                SELECT c.id_cotizacion, c.id_tatuador, u.nombre
                FROM public.cotizaciones c
                LEFT JOIN public.usuarios u ON u.id_usuario = c.id_tatuador
                WHERE c.id_cotizacion::text LIKE %s
                """,
                (prefijo + "%",),
            )
            fila = cur.fetchone()
            if not fila:
                print(f"\nCotización {prefijo}: no existe")
                continue
            print(f"\nCotización {prefijo}: tatuador = {fila['nombre']} ({fila['id_tatuador']})")

            for i in range(8):
                fecha = ahora.date() + timedelta(days=i)
                try:
                    app = obtener_bloques_libres(conn, str(fecha), fila["id_tatuador"])
                except Exception as e:
                    conn.rollback()
                    app = f"ERROR {type(e).__name__}: {e}"
                base = libres_segun_base(cur, fecha, fila["id_tatuador"])
                marca = "OK " if app == base else "DIF"
                print(f"  {marca} {fecha}  app={app}  base={base}")
    finally:
        conn.rollback()
        conn.close()


if __name__ == "__main__":
    main()