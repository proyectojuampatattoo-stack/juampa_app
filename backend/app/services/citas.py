from types import SimpleNamespace
from app.core.database import get_db_connection


def obtener_citas(db, user):
    rol = user.get("rol")
    id_usuario = user.get("id_usuario")
    with db.cursor() as cur:
        if rol == "dueno":
            cur.execute(
                """
                SELECT ci.id_cita, ci.id_cotizacion, ci.fecha_cita, ci.hora_bloque,
                       ci.estado_cita, ci.id_motivo, ci.id_tatuador,
                       c.monto_cotizado, c.estado_caja,
                       cli.nombre AS cliente_nombre, cli.apellido AS cliente_apellido,
                       u.nombre AS tatuador_nombre
                FROM public.citas ci
                JOIN public.cotizaciones c ON ci.id_cotizacion = c.id_cotizacion
                JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
                LEFT JOIN public.usuarios u ON c.id_tatuador = u.id_usuario
                ORDER BY ci.fecha_cita DESC, ci.hora_bloque
                """
            )
        else:
            cur.execute(
                """
                SELECT ci.id_cita, ci.id_cotizacion, ci.fecha_cita, ci.hora_bloque,
                       ci.estado_cita, ci.id_motivo, ci.id_tatuador,
                       c.monto_cotizado, c.estado_caja,
                       cli.nombre AS cliente_nombre, cli.apellido AS cliente_apellido,
                       u.nombre AS tatuador_nombre
                FROM public.citas ci
                JOIN public.cotizaciones c ON ci.id_cotizacion = c.id_cotizacion
                JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
                LEFT JOIN public.usuarios u ON c.id_tatuador = u.id_usuario
                WHERE c.id_tatuador = %s
                ORDER BY ci.fecha_cita DESC, ci.hora_bloque
                """,
                (id_usuario,),
            )
        return cur.fetchall()


def crear_cita(db, datos, user):
    id_usuario = user.get("id_usuario")
    with db.cursor() as cur:
        cur.execute(
            """
            INSERT INTO public.citas
                (id_cotizacion, fecha_cita, hora_bloque, id_tatuador,
                 id_motivo, estado_cita)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id_cita
            """,
            (
                datos.id_cotizacion, datos.fecha_cita, datos.hora_bloque,
                datos.id_tatuador, datos.id_motivo, datos.estado_cita,
            ),
        )
        row = cur.fetchone()

        # Actualizar estado_caja de la cotización si pago acumulado >= 20000
        cur.execute(
            """
            SELECT COALESCE(SUM(p.monto), 0) AS total_pagado
            FROM public.pagos p
            WHERE p.id_cotizacion = %s
            """,
            (datos.id_cotizacion,),
        )
        total_pagado = cur.fetchone()["total_pagado"]

        if total_pagado >= 20000:
            cur.execute(
                """
                UPDATE public.cotizaciones
                SET estado_caja = 'Abonado/confirmado'
                WHERE id_cotizacion = %s
                """,
                (datos.id_cotizacion,),
            )

        db.commit()
        return {"id_cita": row["id_cita"]}


def reagendar_cita(db, id_cita, nueva_fecha, nueva_hora, user):
    id_usuario = user.get("id_usuario")
    with db.cursor() as cur:
        cur.execute(
            """
            UPDATE public.citas
            SET fecha_cita = %s, hora_bloque = %s, estado_cita = 'Reagendada'
            WHERE id_cita = %s
            RETURNING id_cita
            """,
            (nueva_fecha, nueva_hora, id_cita),
        )
        row = cur.fetchone()
        db.commit()
        return {"id_cita": row["id_cita"]}


def cancelar_cita(db, id_cita, id_motivo, user):
    with db.cursor() as cur:
        cur.execute(
            """
            UPDATE public.citas
            SET estado_cita = 'Cancelada', id_motivo = %s
            WHERE id_cita = %s
            RETURNING id_cita
            """,
            (id_motivo, id_cita),
        )
        row = cur.fetchone()
        db.commit()
        return {"id_cita": row["id_cita"]}
