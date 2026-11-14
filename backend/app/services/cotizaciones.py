from types import SimpleNamespace
from app.core.database import get_db_connection


def crear_cotizacion(db, datos):
    with db.cursor() as cur:
        cur.execute(
            """
            INSERT INTO public.cotizaciones
                (id_cliente, id_tatuaje, id_tatuador, monto_cotizado,
                 estado_caja, observaciones, resultado_encuesta)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id_cotizacion
            """,
            (
                datos.id_cliente, datos.id_tatuaje, datos.id_tatuador,
                datos.monto_cotizado, datos.estado_caja,
                datos.observaciones, datos.resultado_encuesta,
            ),
        )
        row = cur.fetchone()
        db.commit()
        return {"id_cotizacion": row["id_cotizacion"]}


def obtener_cotizaciones(db, user):
    rol = user.get("rol")
    id_usuario = user.get("id_usuario")
    with db.cursor() as cur:
        if rol == "dueno":
            cur.execute(
                """
                SELECT c.id_cotizacion, c.id_cliente, c.id_tatuaje, c.id_tatuador,
                       c.monto_cotizado, c.estado_caja, c.observaciones,
                       c.resultado_encuesta, c.created_at,
                       cli.nombre AS cliente_nombre, cli.apellido AS cliente_apellido,
                       u.nombre AS tatuador_nombre
                FROM public.cotizaciones c
                LEFT JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
                LEFT JOIN public.usuarios u ON c.id_tatuador = u.id_usuario
                ORDER BY c.created_at DESC
                """
            )
        else:
            cur.execute(
                """
                SELECT c.id_cotizacion, c.id_cliente, c.id_tatuaje, c.id_tatuador,
                       c.monto_cotizado, c.estado_caja, c.observaciones,
                       c.resultado_encuesta, c.created_at,
                       cli.nombre AS cliente_nombre, cli.apellido AS cliente_apellido,
                       u.nombre AS tatuador_nombre
                FROM public.cotizaciones c
                LEFT JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
                LEFT JOIN public.usuarios u ON c.id_tatuador = u.id_usuario
                WHERE c.id_tatuador = %s
                ORDER BY c.created_at DESC
                """,
                (id_usuario,),
            )
        return cur.fetchall()


def obtener_cotizaciones_seguimiento(db):
    with db.cursor() as cur:
        cur.execute(
            """
            SELECT c.id_cotizacion, cli.nombre AS cliente_nombre,
                   cli.apellido AS cliente_apellido, cli.telefono,
                   c.monto_cotizado, c.estado_caja, c.created_at,
                   (CURRENT_DATE - c.created_at::date) AS dias_sin_abono
            FROM public.cotizaciones c
            JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
            WHERE c.estado_caja IN ('Solo cotizando', 'Abono pendiente')
              AND (CURRENT_DATE - c.created_at::date) > 3
            ORDER BY dias_sin_abono DESC
            """
        )
        return cur.fetchall()


def obtener_detalle_cotizacion(id_cotizacion):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT c.id_cotizacion, c.id_cliente, c.id_tatuaje, c.id_tatuador,
                       c.monto_cotizado, c.estado_caja, c.observaciones,
                       c.resultado_encuesta, c.created_at,
                       cli.id_cliente AS cliente_id,
                       cli.nombre AS cliente_nombre, cli.apellido AS cliente_apellido,
                       cli.telefono, cli.correo, cli.instagram, cli.ciudad,
                       cli.medio_contacto,
                       t.id_tatuaje AS tatuaje_id,
                       t.estilo, t.categoria, t.zona_cuerpo, t.tamano,
                       u.id_usuario AS tatuador_id,
                       u.nombre AS tatuador_nombre
                FROM public.cotizaciones c
                LEFT JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
                LEFT JOIN public.tatuajes t ON c.id_tatuaje = t.id_tatuaje
                LEFT JOIN public.usuarios u ON c.id_tatuador = u.id_usuario
                WHERE c.id_cotizacion = %s
                """,
                (id_cotizacion,),
            )
            cotizacion = cur.fetchone()

            if not cotizacion:
                return None

            cur.execute(
                """
                SELECT p.id_pago, p.fecha_pago, p.tipo_pago, p.monto,
                       p.id_usuario_registra
                FROM public.pagos p
                WHERE p.id_cotizacion = %s
                ORDER BY p.fecha_pago DESC
                """,
                (id_cotizacion,),
            )
            pagos = cur.fetchall()

            cur.execute(
                """
                SELECT ci.id_cita, ci.fecha_cita, ci.hora_bloque,
                       ci.estado_cita, ci.id_motivo, ci.created_at
                FROM public.citas ci
                WHERE ci.id_cotizacion = %s
                ORDER BY ci.fecha_cita DESC
                """,
                (id_cotizacion,),
            )
            citas = cur.fetchall()

            cur.execute(
                """
                SELECT r.id_reactivacion, r.tipo_mensaje,
                       r.fecha_generacion, r.fecha_confirmado_envio,
                       r.id_motivo_cierre
                FROM public.reactivaciones r
                WHERE r.id_cotizacion = %s
                ORDER BY r.fecha_generacion DESC
                """,
                (id_cotizacion,),
            )
            seguimientos = cur.fetchall()

        return {
            "cotizacion": {
                "id_cotizacion": cotizacion["id_cotizacion"],
                "id_cliente": cotizacion["id_cliente"],
                "id_tatuaje": cotizacion["id_tatuaje"],
                "id_tatuador": cotizacion["id_tatuador"],
                "monto_cotizado": cotizacion["monto_cotizado"],
                "estado_caja": cotizacion["estado_caja"],
                "observaciones": cotizacion["observaciones"],
                "resultado_encuesta": cotizacion["resultado_encuesta"],
                "created_at": str(cotizacion["created_at"]) if cotizacion["created_at"] else None,
            },
            "cliente": {
                "id_cliente": cotizacion["cliente_id"],
                "nombre": cotizacion["cliente_nombre"],
                "apellido": cotizacion["cliente_apellido"],
                "telefono": cotizacion["telefono"],
                "correo": cotizacion["correo"],
                "instagram": cotizacion["instagram"],
                "ciudad": cotizacion["ciudad"],
                "medio_contacto": cotizacion["medio_contacto"],
            },
            "tatuaje": {
                "id_tatuaje": cotizacion["tatuaje_id"],
                "estilo": cotizacion["estilo"],
                "categoria": cotizacion["categoria"],
                "zona_cuerpo": cotizacion["zona_cuerpo"],
                "tamano": cotizacion["tamano"],
            },
            "tatuador": {
                "id_usuario": cotizacion["tatuador_id"],
                "nombre": cotizacion["tatuador_nombre"],
            },
            "pagos": pagos or [],
            "citas": citas or [],
            "seguimientos": seguimientos or [],
        }
    finally:
        conn.close()
