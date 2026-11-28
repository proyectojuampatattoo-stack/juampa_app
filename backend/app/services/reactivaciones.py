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


def generar_pendientes(db, user):
    """Crea reactivaciones pendientes sin duplicar las ya existentes.

    Tipos:
      - 'Reactivacion Cotizacion': cotizaciones estancadas > 3 días
        (Solo cotizando / Abono pendiente).
      - 'Recordatorio Dia Previo': citas Agendadas para mañana.
      - 'Encuesta Satisfaccion': citas Atendidas de hoy.

    No crea una reactivacion si ya existe una con el mismo tipo y
    fecha_confirmado_envio IS NULL para esa cotizacion.
    """
    id_usuario = user.get("id_usuario")
    with db.cursor() as cur:
        # 1) Reactivacion Cotizacion para cotizaciones estancadas > 3 dias
        cur.execute(
            """
            INSERT INTO public.reactivaciones
                (id_cotizacion, tipo_mensaje, id_usuario_confirma)
            SELECT c.id_cotizacion, 'Reactivacion Cotizacion', %s
            FROM public.cotizaciones c
            WHERE c.estado_caja IN ('Solo cotizando', 'Abono pendiente')
              AND (CURRENT_DATE - c.created_at::date) > 3
              AND NOT EXISTS (
                  SELECT 1 FROM public.reactivaciones r
                  WHERE r.id_cotizacion = c.id_cotizacion
                    AND r.tipo_mensaje = 'Reactivacion Cotizacion'
              )
            """,
            (id_usuario,),
        )

        # 2) Recordatorio Dia Previo para citas Agendadas de manana
        cur.execute(
            """
            INSERT INTO public.reactivaciones
                (id_cotizacion, tipo_mensaje, id_usuario_confirma)
            SELECT ci.id_cotizacion, 'Recordatorio Dia Previo', %s
            FROM public.citas ci
            WHERE ci.estado_cita = 'Agendada'
              AND ci.fecha_cita = CURRENT_DATE + 1
              AND NOT EXISTS (
                  SELECT 1 FROM public.reactivaciones r
                  WHERE r.id_cotizacion = ci.id_cotizacion
                    AND r.tipo_mensaje = 'Recordatorio Dia Previo'
              )
            """,
            (id_usuario,),
        )

        # 3) Encuesta Satisfaccion para citas Atendidas de hoy
        cur.execute(
            """
            INSERT INTO public.reactivaciones
                (id_cotizacion, tipo_mensaje, id_usuario_confirma)
            SELECT ci.id_cotizacion, 'Encuesta Satisfaccion', %s
            FROM public.citas ci
            WHERE ci.estado_cita = 'Atendida'
              AND ci.fecha_cita = CURRENT_DATE
              AND NOT EXISTS (
                  SELECT 1 FROM public.reactivaciones r
                  WHERE r.id_cotizacion = ci.id_cotizacion
                    AND r.tipo_mensaje = 'Encuesta Satisfaccion'
              )
            """,
            (id_usuario,),
        )
        db.commit()
        return {"generado": True}


def confirmar_envio(db, id_reactivacion, user):
    """Marca una reactivacion como enviada (fecha_confirmado_envio = ahora).

    Args:
        db: conexion a la base de datos.
        id_reactivacion: UUID de la reactivacion.
        user: dict con id_usuario del solicitante.

    Returns:
        dict con id_reactivacion y confirmado=True, o None si no existe
        o ya estaba confirmada.
    """
    id_usuario = user.get("id_usuario")
    with db.cursor() as cur:
        cur.execute(
            """
            UPDATE public.reactivaciones
            SET fecha_confirmado_envio = CURRENT_TIMESTAMP,
                id_usuario_confirma = %s
            WHERE id_reactivacion = %s
              AND fecha_confirmado_envio IS NULL
            RETURNING id_reactivacion
            """,
            (id_usuario, id_reactivacion),
        )
        row = cur.fetchone()
        db.commit()
        if not row:
            return None
        return {"id_reactivacion": row["id_reactivacion"], "confirmado": True}


def cerrar_con_motivo(db, id_reactivacion, id_motivo_cierre, id_usuario_confirma=None):
    """Cierra una reactivacion con un motivo y cancela su cotizacion.

    Cancela las citas activas de la cotizacion y pone estado_caja = 'Cancelado'.
    Cierra la reactivacion seteando id_motivo_cierre.

    Args:
        db: conexion a la base de datos.
        id_reactivacion: UUID de la reactivacion.
        id_motivo_cierre: id_motivo del cierre.

    Returns:
        dict con id_reactivacion, id_cotizacion y cerrado=True, o None si no
        existe la reactivacion.
    """
    with db.cursor() as cur:
        cur.execute(
            """
            SELECT id_cotizacion, fecha_confirmado_envio, id_motivo_cierre
            FROM public.reactivaciones
            WHERE id_reactivacion = %s
            """,
            (id_reactivacion,),
        )
        row = cur.fetchone()
        if not row:
            return None
        id_cotizacion = row["id_cotizacion"]
        if row["fecha_confirmado_envio"] is None:
            raise ValueError(
                "No se puede cerrar una reactivacion que no ha sido confirmada como enviada."
            )
        if row["id_motivo_cierre"] is not None:
            raise ValueError("La reactivacion ya esta cerrada.")

        # Obtener motivo por defecto para cancelar citas ('Cliente no asistió')
        cur.execute(
            """
            SELECT id_motivo FROM public.motivos
            WHERE descripcion = 'Cliente no asistió'
            LIMIT 1
            """
        )
        motivo_row = cur.fetchone()
        id_motivo_cancel = motivo_row["id_motivo"] if motivo_row else None

        # Cancelar citas activas de la cotizacion
        cur.execute(
            """
            UPDATE public.citas
            SET estado_cita = 'Cancelada', id_motivo = %s
            WHERE id_cotizacion = %s
              AND estado_cita IN ('Agendada', 'Reagendada')
            """,
            (id_motivo_cancel, id_cotizacion),
        )

        # Cancelar la cotizacion
        cur.execute(
            """
            UPDATE public.cotizaciones
            SET estado_caja = 'Cancelado'
            WHERE id_cotizacion = %s
              AND estado_caja <> 'Cancelado'
            RETURNING id_cotizacion
            """,
            (id_cotizacion,),
        )

        # Cerrar la reactivacion con el motivo de cierre y responsable
        cur.execute(
            """
            UPDATE public.reactivaciones
            SET id_motivo_cierre = %s,
                id_usuario_confirma = COALESCE(%s, id_usuario_confirma)
            WHERE id_reactivacion = %s
            RETURNING id_reactivacion
            """,
            (id_motivo_cierre, id_usuario_confirma, id_reactivacion),
        )
        db.commit()
        return {
            "id_reactivacion": id_reactivacion,
            "id_cotizacion": id_cotizacion,
            "cerrado": True,
        }
