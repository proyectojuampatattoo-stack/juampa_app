from datetime import date

import uuid

from app.core.database import get_db_connection
from app.validators.edad import calcular_edad, validar_mayoria_edad
from app.validators.estado_caja import validar_transicion_estado_caja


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
                datos.observaciones, None,
            ),
        )
        row = cur.fetchone()
        db.commit()
        return {"id_cotizacion": row["id_cotizacion"]}


def crear_cotizacion_completa(db, cliente, tatuaje, cotizacion, id_cliente_existente=None):
    """Crea una cotización en una sola transacción, reutilizando el cliente permitido.

    Args:
        cliente: MagicMock/dict con campos de clientes.
        tatuaje: MagicMock/dict con campos de tatuajes.
        cotizacion: MagicMock/dict con campos de cotizaciones.
    Returns:
        dict con id_cliente, id_tatuaje, id_cotizacion.
    """
    if any(
        not getattr(tatuaje, campo, None)
        or not str(getattr(tatuaje, campo)).strip()
        for campo in ("estilo", "zona_cuerpo", "tamano")
    ):
        raise ValueError("El estilo, la zona del cuerpo y el tamaño del tatuaje son obligatorios.")

    with db.cursor() as cur:
        cliente_existente_id = getattr(cliente, "id_cliente", None)
        if id_cliente_existente:
            id_cliente = id_cliente_existente
        elif cliente_existente_id:
            rol = getattr(cotizacion, "rol_usuario", None)
            id_usuario = cotizacion.id_tatuador
            if rol == "dueno":
                cur.execute(
                    """
                    SELECT id_cliente
                    FROM public.clientes
                    WHERE id_cliente = %s
                    """,
                    (cliente_existente_id,),
                )
            elif rol == "tatuador" and id_usuario:
                cur.execute(
                    """
                    SELECT id_cliente
                    FROM public.clientes
                    WHERE id_cliente = %s AND id_usuario_creador = %s
                    """,
                    (cliente_existente_id, id_usuario),
                )
            else:
                raise ValueError("No tienes permiso para usar este cliente.")

            cliente_row = cur.fetchone()
            if not cliente_row:
                raise ValueError("El cliente seleccionado no existe o no está disponible.")
            id_cliente = cliente_row["id_cliente"]
        else:
            # Buscar cliente existente por teléfono antes de insertar
            cur.execute(
                """
                SELECT id_cliente
                FROM public.clientes
                WHERE telefono = %s
                """,
                (cliente.telefono,),
            )
            cliente_existente = cur.fetchone()
            if cliente_existente:
                id_cliente = cliente_existente["id_cliente"]
            else:
                fecha_nacimiento = getattr(cliente, "fecha_nacimiento", None)
                autorizacion_tutor = getattr(cliente, "autorizacion_tutor", False)
                if isinstance(fecha_nacimiento, date):
                    validar_mayoria_edad(fecha_nacimiento, autorizacion_tutor)
                    edad = calcular_edad(fecha_nacimiento)
                else:
                    edad = None
                cur.execute(
                    """
                    INSERT INTO public.clientes
                        (nombre, apellido, telefono, correo, instagram,
                         sexo, edad, ciudad, medio_contacto, fecha_nacimiento,
                         autorizacion_tutor, id_usuario_creador)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id_cliente
                    """,
                    (
                        cliente.nombre, cliente.apellido, cliente.telefono, cliente.correo,
                        cliente.instagram, cliente.sexo, edad, cliente.ciudad,
                        cliente.medio_contacto, fecha_nacimiento,
                        autorizacion_tutor, cotizacion.id_tatuador,
                    ),
                )
                id_cliente = cur.fetchone()["id_cliente"]

        # Insertar tatuaje
        cur.execute(
            """
            INSERT INTO public.tatuajes
                (estilo, categoria, zona_cuerpo, tamano)
            VALUES (%s, %s, %s, %s)
            RETURNING id_tatuaje
            """,
            (
                tatuaje.estilo, tatuaje.categoria, tatuaje.zona_cuerpo, tatuaje.tamano,
            ),
        )
        id_tatuaje = cur.fetchone()["id_tatuaje"]

        # Insertar cotización
        cur.execute(
            """
            INSERT INTO public.cotizaciones
                (id_cliente, id_tatuaje, id_tatuador, monto_cotizado,
                 estado_caja, observaciones, resultado_encuesta)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id_cotizacion
            """,
            (
                id_cliente, id_tatuaje, cotizacion.id_tatuador,
                cotizacion.monto_cotizado, cotizacion.estado_caja,
                cotizacion.observaciones, None,
            ),
        )
        id_cotizacion = cur.fetchone()["id_cotizacion"]

        db.commit()
        return {
            "id_cliente": id_cliente,
            "id_tatuaje": id_tatuaje,
            "id_cotizacion": id_cotizacion,
        }


def cambiar_estado_cotizacion(db, id_cotizacion, nuevo_estado, user):
    """Cambia el estado_caja de una cotización validando la transición.

    Args:
        id_cotizacion: UUID de la cotización.
        nuevo_estado: uno de los estados válidos de estado_caja.
        user: dict con rol e id_usuario para validar propiedad.
    """
    user_rol = user.get("rol")
    id_usuario = user.get("id_usuario")

    with db.cursor() as cur:
        # Verificar propiedad/rol
        cur.execute(
            """
            SELECT estado_caja, id_tatuador
            FROM public.cotizaciones
            WHERE id_cotizacion = %s
            """,
            (id_cotizacion,),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Cotización {id_cotizacion} no encontrada.")

        estado_actual = row["estado_caja"]
        id_tatuador = row["id_tatuador"]

        if user_rol != "dueno" and str(id_tatuador) != str(id_usuario):
            raise ValueError("No tienes permiso para modificar esta cotización.")

        validar_transicion_estado_caja(estado_actual, nuevo_estado)

        cur.execute(
            """
            UPDATE public.cotizaciones
            SET estado_caja = %s
            WHERE id_cotizacion = %s
            RETURNING id_cotizacion
            """,
            (nuevo_estado, id_cotizacion),
        )
        updated = cur.fetchone()
        db.commit()
        return {"id_cotizacion": updated["id_cotizacion"], "estado_caja": nuevo_estado}


def cancelar_cotizacion(db, id_cotizacion, user):
    """Cancela una cotización y todas sus citas activas.

    Args:
        id_cotizacion: UUID de la cotización.
        user: dict con rol e id_usuario.
    """
    user_rol = user.get("rol")
    id_usuario = user.get("id_usuario")

    with db.cursor() as cur:
        # Verificar propiedad/rol
        cur.execute(
            """
            SELECT estado_caja, id_tatuador
            FROM public.cotizaciones
            WHERE id_cotizacion = %s
            """,
            (id_cotizacion,),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Cotización {id_cotizacion} no encontrada.")

        if row["estado_caja"] == "Cancelado":
            raise ValueError("La cotización ya está cancelada.")

        if user_rol != "dueno" and row["id_tatuador"] != id_usuario:
            raise ValueError("No tienes permiso para cancelar esta cotización.")

        # Obtener id_motivo para 'Cliente no asistió' (motivo por defecto de cancelación)
        cur.execute(
            """
            SELECT id_motivo FROM public.motivos
            WHERE descripcion = 'Cliente no asistió'
            LIMIT 1
            """
        )
        motivo_row = cur.fetchone()
        id_motivo = motivo_row["id_motivo"] if motivo_row else None

        # Cancelar citas activas de esta cotización
        cur.execute(
            """
            UPDATE public.citas
            SET estado_cita = 'Cancelada', id_motivo = %s
            WHERE id_cotizacion = %s
              AND estado_cita IN ('Agendada', 'Reagendada')
            """,
            (id_motivo, id_cotizacion),
        )

        # Cambiar estado de la cotización
        validar_transicion_estado_caja(row["estado_caja"], "Cancelado")
        cur.execute(
            """
            UPDATE public.cotizaciones
            SET estado_caja = 'Cancelado'
            WHERE id_cotizacion = %s
            RETURNING id_cotizacion
            """,
            (id_cotizacion,),
        )
        updated = cur.fetchone()

        # Registrar trazabilidad de cierre en reactivaciones
        cur.execute(
            """
            UPDATE public.reactivaciones
            SET id_motivo_cierre = COALESCE(id_motivo_cierre, %s),
                id_usuario_confirma = COALESCE(%s, id_usuario_confirma),
                fecha_confirmado_envio = COALESCE(fecha_confirmado_envio, NOW())
            WHERE id_cotizacion = %s
              AND id_motivo_cierre IS NULL
            RETURNING id_reactivacion
            """,
            (id_motivo, id_usuario, id_cotizacion),
        )
        if not cur.fetchone():
            cur.execute(
                """
                INSERT INTO public.reactivaciones (
                    id_cotizacion, tipo_mensaje, fecha_confirmado_envio,
                    id_usuario_confirma, id_motivo_cierre
                )
                VALUES (%s, 'Reactivacion Cotizacion', NOW(), %s, %s)
                """,
                (id_cotizacion, id_usuario, id_motivo),
            )
        db.commit()
        return {"id_cotizacion": updated["id_cotizacion"], "estado_caja": "Cancelado"}


def finalizar_cotizacion(db, id_cotizacion, resultado_encuesta=None, user=None):
    """Finaliza una cotización sin alterar el estado de citas futuras.

    Args:
        id_cotizacion: UUID de la cotización.
        resultado_encuesta: integer 1-5 opcional.
        user: dict con rol e id_usuario para validar propiedad.
    """
    user_rol = user.get("rol") if user else None
    id_usuario = user.get("id_usuario") if user else None
    from app.services.citas import marcar_citas_vencidas_atendidas

    if user:
        marcar_citas_vencidas_atendidas(db, user, id_cotizacion)

    with db.cursor() as cur:
        # Verificar propiedad/rol
        cur.execute(
            """
            SELECT estado_caja, id_tatuador
            FROM public.cotizaciones
            WHERE id_cotizacion = %s
            """,
            (id_cotizacion,),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Cotización {id_cotizacion} no encontrada.")

        if row["estado_caja"] == "Finalizado":
            raise ValueError("La cotización ya está finalizada.")

        if user_rol != "dueno" and row["id_tatuador"] != id_usuario:
            raise ValueError("No tienes permiso para finalizar esta cotización.")

        cur.execute(
            """
            SELECT id_cita
            FROM public.citas
            WHERE id_cotizacion = %s
              AND estado_cita IN ('Agendada', 'Reagendada')
            LIMIT 1
            """,
            (id_cotizacion,),
        )
        if cur.fetchone():
            raise ValueError(
                "No se puede finalizar la cotización mientras tenga una cita activa."
            )

        validar_transicion_estado_caja(row["estado_caja"], "Finalizado")
        # La atención de las citas se registra al pasar su fecha y bloque.
        cur.execute(
            """
            UPDATE public.cotizaciones
            SET estado_caja = 'Finalizado',
                resultado_encuesta = COALESCE(%s, resultado_encuesta)
            WHERE id_cotizacion = %s
            RETURNING id_cotizacion
            """,
            (resultado_encuesta, id_cotizacion),
        )
        updated = cur.fetchone()
        db.commit()
        return {"id_cotizacion": updated["id_cotizacion"], "estado_caja": "Finalizado"}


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


def obtener_detalle_cotizacion(id_cotizacion, user=None):
    """Obtiene el detalle completo de una cotización con validación de rol/propiedad.

    Args:
        id_cotizacion: UUID de la cotización.
        user: dict con rol e id_usuario. Si es tatuador, solo verá sus propias cotizaciones.
              Si es dueño, verá todas. Si es None, no hay validación de propiedad (usar con cuidado).
    """
    user_rol = user.get("rol") if user else None
    id_usuario = user.get("id_usuario") if user else None

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Validar propiedad si se proporciona user y no es dueño
            if user_rol and user_rol != "dueno":
                cur.execute(
                    """
                    SELECT id_tatuador FROM public.cotizaciones
                    WHERE id_cotizacion = %s
                    """,
                    (id_cotizacion,),
                )
                prop = cur.fetchone()
                if not prop:
                    return None
                # Si es tatuador, solo puede ver sus propias cotizaciones
                # Comparar con el id_usuario del user actual
                if user_rol == "tatuador" and str(prop["id_tatuador"]) != str(id_usuario):
                    return None
                # Si es otro rol distinto de dueño y no es su cotización, denegar
                if user_rol != "tatuador" and user_rol != "dueno":
                    if str(prop["id_tatuador"]) != str(id_usuario):
                        return None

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
                       r.id_motivo_cierre, r.id_usuario_confirma,
                       m.descripcion AS motivo_cierre,
                       u_conf.nombre AS usuario_confirma_nombre
                FROM public.reactivaciones r
                LEFT JOIN public.motivos m ON r.id_motivo_cierre = m.id_motivo
                LEFT JOIN public.usuarios u_conf ON r.id_usuario_confirma = u_conf.id_usuario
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


DIAS_VENCIMIENTO = 30

_FILTRO_VENCIDAS = """
    c.estado_caja IN ('Solo cotizando', 'Abono pendiente')
    AND NOT EXISTS (
        SELECT 1 FROM public.pagos p WHERE p.id_cotizacion = c.id_cotizacion
    )
    AND GREATEST(c.created_at, COALESCE((
        SELECT MAX(r.fecha_confirmado_envio) FROM public.reactivaciones r
        WHERE r.id_cotizacion = c.id_cotizacion
    ), c.created_at)) < CURRENT_DATE - %s
"""


def obtener_cotizaciones_vencidas(db, user, dias=DIAS_VENCIMIENTO):
    """Devuelve cotizaciones vencidas (sin pago y sin movimiento reciente). Solo dueño."""
    if user.get("rol") != "dueno":
        raise ValueError("Solo el dueño puede consultar cotizaciones vencidas.")
    with db.cursor() as cur:
        cur.execute(
            f"""
            SELECT c.id_cotizacion, c.estado_caja, c.monto_cotizado, c.created_at,
                   cli.nombre AS cliente_nombre, cli.apellido AS cliente_apellido
            FROM public.cotizaciones c
            JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
            WHERE {_FILTRO_VENCIDAS}
            ORDER BY c.created_at
            """,
            (dias,),
        )
        return cur.fetchall()


def vencer_cotizaciones(db, user, dias=DIAS_VENCIMIENTO):
    """Cancela las cotizaciones vencidas. Solo dueño. Devuelve cantidad vencidas."""
    if user.get("rol") != "dueno":
        raise ValueError("Solo el dueño puede vencer cotizaciones.")
    id_usuario_confirma = user.get("id_usuario")
    with db.cursor() as cur:
        # Obtener el id del motivo 'Sin respuesta a confirmación'
        cur.execute(
            """
            SELECT id_motivo FROM public.motivos
            WHERE descripcion = 'Sin respuesta a confirmación'
            LIMIT 1
            """
        )
        motivo_row = cur.fetchone()
        id_motivo_cierre = motivo_row["id_motivo"] if motivo_row else None

        cur.execute(
            f"""
            UPDATE public.cotizaciones
            SET estado_caja = 'Cancelado'
            WHERE id_cotizacion IN (
                SELECT c.id_cotizacion
                FROM public.cotizaciones c
                WHERE {_FILTRO_VENCIDAS}
            )
            RETURNING id_cotizacion
            """,
            (dias,),
        )
        rows = cur.fetchall()
        for fila in rows:
            id_cotizacion = fila["id_cotizacion"]
            cur.execute(
                """
                INSERT INTO public.reactivaciones
                    (id_reactivacion, id_cotizacion, tipo_mensaje,
                     fecha_confirmado_envio, id_usuario_confirma, id_motivo_cierre)
                VALUES (%s, %s, 'Reactivacion Cotizacion', NOW(), %s, %s)
                """,
                (
                    str(uuid.uuid4()), id_cotizacion,
                    id_usuario_confirma, id_motivo_cierre,
                ),
            )
        db.commit()
        return {"vencidas": len(rows)}
