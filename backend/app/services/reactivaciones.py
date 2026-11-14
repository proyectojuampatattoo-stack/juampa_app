from types import SimpleNamespace
from app.core.database import get_db_connection


def crear_reactivacion(db, datos):
    with db.cursor() as cur:
        cur.execute(
            """
            INSERT INTO public.reactivaciones
                (id_cotizacion, tipo_mensaje, fecha_confirmado_envio,
                 id_usuario_confirma, id_motivo_cierre)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id_reactivacion
            """,
            (
                datos.id_cotizacion, datos.tipo_mensaje,
                datos.fecha_confirmado_envio, datos.id_usuario_confirma,
                datos.id_motivo_cierre,
            ),
        )
        row = cur.fetchone()
        db.commit()
        return {"id_reactivacion": row["id_reactivacion"]}
