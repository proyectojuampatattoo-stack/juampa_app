from types import SimpleNamespace
from app.core.database import get_db_connection


def crear_tatuaje(db, datos):
    with db.cursor() as cur:
        cur.execute(
            """
            INSERT INTO public.tatuajes
                (estilo, categoria, zona_cuerpo, tamano)
            VALUES (%s, %s, %s, %s)
            RETURNING id_tatuaje
            """,
            (datos.estilo, datos.categoria, datos.zona_cuerpo, datos.tamano),
        )
        row = cur.fetchone()
        db.commit()
        return {"id_tatuaje": row["id_tatuaje"]}
