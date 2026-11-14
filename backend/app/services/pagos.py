from types import SimpleNamespace
from app.core.database import get_db_connection


def registrar_pago(db, datos, id_usuario):
    with db.cursor() as cur:
        cur.execute(
            """
            INSERT INTO public.pagos
                (id_cotizacion, monto, tipo_pago, id_usuario_registra)
            VALUES (%s, %s, %s, %s)
            RETURNING id_pago
            """,
            (datos.id_cotizacion, datos.monto, datos.tipo_pago, id_usuario),
        )
        row = cur.fetchone()
        db.commit()
        return {"id_pago": row["id_pago"]}
