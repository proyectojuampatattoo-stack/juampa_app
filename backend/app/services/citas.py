from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from app.core.database import get_db_connection
from app.validators.agenda import (
    bloque_disponible,
    validar_bloque_disponible,
    validar_motivo_requerido,
    motivo_requerido,
    validar_reagendamiento_disponible,
    motivo_bloque_no_agendable,
)
from app.validators.estado_caja import (
    transicion_valida,
    validar_transicion_estado_caja,
)
from app.validators.pagos import ABONO_MINIMO


_ZONA_HORARIA_CHILE = ZoneInfo("America/Santiago")


def _ahora_chile(ahora=None):
    if ahora is None:
        return datetime.now(_ZONA_HORARIA_CHILE)
    if ahora.tzinfo is None:
        return ahora.replace(tzinfo=_ZONA_HORARIA_CHILE)
    return ahora.astimezone(_ZONA_HORARIA_CHILE)


def _fecha_hora_cita(fecha, hora):
    if isinstance(fecha, str):
        fecha = date.fromisoformat(fecha[:10])
    if isinstance(hora, str):
        hora = time.fromisoformat(hora)
    return datetime.combine(fecha, hora).replace(tzinfo=_ZONA_HORARIA_CHILE)


def marcar_citas_vencidas_atendidas(db, user, id_cotizacion=None, ahora=None):
    """Marca como atendidas las citas cuyo bloque ya pasó, sin alterar canceladas."""
    rol = user.get("rol") if user else None
    parametros = []
    condiciones = [
        "ci.id_cotizacion = c.id_cotizacion",
        "ci.estado_cita IN ('Agendada', 'Reagendada')",
    ]

    if rol != "dueno":
        id_usuario = user.get("id_usuario") if user else None
        if rol != "tatuador" or not id_usuario:
            raise ValueError("No tienes permiso para actualizar estas citas.")
        condiciones.append("c.id_tatuador = %s")
        parametros.append(id_usuario)

    if id_cotizacion:
        condiciones.append("ci.id_cotizacion = %s")
        parametros.append(id_cotizacion)

    ahora_chile = _ahora_chile(ahora)

    with db.cursor() as cur:
        cur.execute(
            f"""
            SELECT ci.id_cita, ci.fecha_cita, ci.hora_bloque
            FROM public.citas ci
            JOIN public.cotizaciones c ON ci.id_cotizacion = c.id_cotizacion
            WHERE {" AND ".join(condiciones)}
            """,
            tuple(parametros),
        )
        citas = cur.fetchall()
        vencidas = []
        for cita in citas:
            fecha_hora_cita = _fecha_hora_cita(
                cita["fecha_cita"], cita["hora_bloque"]
            )
            if fecha_hora_cita <= ahora_chile:
                cur.execute(
                    """
                    UPDATE public.citas
                    SET estado_cita = 'Atendida'
                    WHERE id_cita = %s
                      AND estado_cita IN ('Agendada', 'Reagendada')
                    """,
                    (cita["id_cita"],),
                )
                vencidas.append(cita["id_cita"])
        return vencidas


def obtener_citas(db, user):
    marcar_citas_vencidas_atendidas(db, user)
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
                LEFT JOIN public.usuarios u ON ci.id_tatuador = u.id_usuario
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
                LEFT JOIN public.usuarios u ON ci.id_tatuador = u.id_usuario
                WHERE c.id_tatuador = %s
                ORDER BY ci.fecha_cita DESC, ci.hora_bloque
                """,
                (id_usuario,),
            )
        return cur.fetchall()


def _actualizar_estado_caja(cur, id_cotizacion):
    """Sube estado_caja de la cotización según el total pagado (>= $20.000)."""
    cur.execute(
        """
        SELECT COALESCE(SUM(p.monto), 0) AS total_pagado,
               c.estado_caja, c.monto_cotizado
        FROM public.cotizaciones c
        LEFT JOIN public.pagos p ON p.id_cotizacion = c.id_cotizacion
        WHERE c.id_cotizacion = %s
        GROUP BY c.estado_caja, c.monto_cotizado
        """,
        (id_cotizacion,),
    )
    fila = cur.fetchone()
    if not fila:
        return
    total_pagado = fila["total_pagado"]
    estado_actual = fila["estado_caja"]

    if total_pagado >= ABONO_MINIMO and estado_actual == "Solo cotizando":
        validar_transicion_estado_caja("Solo cotizando", "Abono pendiente")
        cur.execute(
            """
            UPDATE public.cotizaciones
            SET estado_caja = 'Abono pendiente'
            WHERE id_cotizacion = %s
            """,
            (id_cotizacion,),
        )
        estado_actual = "Abono pendiente"

    if total_pagado >= ABONO_MINIMO and estado_actual == "Abono pendiente":
        validar_transicion_estado_caja("Abono pendiente", "Abonado/confirmado")
        cur.execute(
            """
            UPDATE public.cotizaciones
            SET estado_caja = 'Abonado/confirmado'
            WHERE id_cotizacion = %s
            """,
            (id_cotizacion,),
        )


def crear_cita(db, datos, user):
    id_usuario = user.get("id_usuario")
    id_cotizacion = datos.id_cotizacion
    if _fecha_hora_cita(datos.fecha_cita, datos.hora_bloque) <= _ahora_chile():
        raise ValueError("No se puede agendar un bloque que ya pasó.")
    fecha_cita = (
        datos.fecha_cita
        if isinstance(datos.fecha_cita, date)
        else date.fromisoformat(datos.fecha_cita[:10])
    )
    hora_bloque = (
        datos.hora_bloque.strftime("%H:%M")
        if isinstance(datos.hora_bloque, time)
        else str(datos.hora_bloque)[:5]
    )
    if motivo_bloque_no_agendable(fecha_cita, hora_bloque, _ahora_chile()) == "Feriado":
        raise ValueError("No se puede agendar en un feriado. Elige otro día.")
    marcar_citas_vencidas_atendidas(db, user, id_cotizacion)

    with db.cursor() as cur:
        # Verificar que el bloque esté disponible (usando fn_bloque_disponible de BD)
        cur.execute(
            """
            SELECT public.fn_bloque_disponible(%s, %s, %s) AS disponible
            """,
            (datos.fecha_cita, datos.hora_bloque, datos.id_tatuador),
        )
        disponible = cur.fetchone()["disponible"]
        if not disponible:
            raise ValueError(
                f"El bloque {datos.fecha_cita} {datos.hora_bloque} "
                f"ya está ocupado para el tatuador {datos.id_tatuador}."
            )

        # No se permite crear si la cotización ya tiene una cita activa
        cur.execute(
            """
            SELECT 1 AS existe
            FROM public.citas
            WHERE id_cotizacion = %s
              AND estado_cita IN ('Agendada', 'Reagendada')
            LIMIT 1
            """,
            (id_cotizacion,),
        )
        if cur.fetchone():
            raise ValueError(
                "Esta cotización ya tiene una cita activa. Usa Reagendar."
            )

        # El abono mínimo para confirmar la cita es $20.000
        cur.execute(
            """
            SELECT COALESCE(SUM(p.monto), 0) AS total_pagado
            FROM public.cotizaciones c
            LEFT JOIN public.pagos p ON p.id_cotizacion = c.id_cotizacion
            WHERE c.id_cotizacion = %s
            """,
            (id_cotizacion,),
        )
        total_pagado = cur.fetchone()["total_pagado"]
        if total_pagado < ABONO_MINIMO:
            raise ValueError(
                "El abono mínimo para confirmar la cita es $20.000."
            )

        # id_motivo = NULL para citas Agendada
        id_motivo = datos.id_motivo
        if datos.estado_cita == "Agendada":
            id_motivo = None
        elif datos.estado_cita in ("Cancelada", "Reagendada"):
            validar_motivo_requerido(datos.estado_cita, id_motivo)

        cur.execute(
            """
            INSERT INTO public.citas
                (id_cotizacion, fecha_cita, hora_bloque, id_tatuador,
                 id_motivo, estado_cita)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id_cita
            """,
            (
                id_cotizacion, datos.fecha_cita, datos.hora_bloque,
                datos.id_tatuador, id_motivo, datos.estado_cita,
            ),
        )
        row = cur.fetchone()

        _actualizar_estado_caja(cur, id_cotizacion)

        db.commit()
        return {"id_cita": row["id_cita"]}


def obtener_bloques_libres(db, fecha, id_tatuador, agora=None):
    """Devuelve la lista de bloques horarios disponibles para un tatuador en una fecha.

    Args:
        db: conexión a la base de datos.
        fecha: date o str con la fecha.
        id_tatuador: UUID del tatuador.

    Returns:
        list de str con los bloques libres, ej: ["10:00", "13:00", "16:00", "18:00"].
    """
    bloques = ["10:00", "13:00", "16:00", "18:00"]
    libres = []
    fecha_dt = date.fromisoformat(fecha) if isinstance(fecha, str) else fecha
    hoy = date.today()
    agora_chile = _ahora_chile(agora) if agora else _ahora_chile()
    with db.cursor() as cur:
        for bloque in bloques:
            motivo = motivo_bloque_no_agendable(fecha_dt, bloque, agora_chile)
            if motivo in ("Feriado", "Pasado"):
                continue
            if agora and _fecha_hora_cita(fecha, bloque) <= agora_chile:
                continue
            if (agora is not None and fecha_dt == hoy) and _fecha_hora_cita(fecha, bloque) <= agora_chile:
                continue
            # Convertir bloque a objeto time para evitar problemas de casteo
            # text -> time en PostgreSQL (la columna guarda "16:00:00" con segundos)
            bloque_time = time.fromisoformat(bloque)
            cur.execute(
                """
                SELECT public.fn_bloque_disponible(%s, %s, %s) AS disponible
                """,
                (fecha, bloque_time, id_tatuador),
            )
            if cur.fetchone()["disponible"]:
                libres.append(bloque)
    return libres


def reagendar_cita(db, id_cita, nueva_fecha, nueva_hora, user, id_motivo=None):
    id_usuario = user.get("id_usuario")
    if _fecha_hora_cita(nueva_fecha, nueva_hora) <= _ahora_chile():
        raise ValueError("No se puede reagendar a un bloque que ya pasó.")
    fecha_nueva = (
        nueva_fecha
        if isinstance(nueva_fecha, date)
        else date.fromisoformat(nueva_fecha[:10])
    )
    hora_nueva = (
        nueva_hora.strftime("%H:%M")
        if isinstance(nueva_hora, time)
        else str(nueva_hora)[:5]
    )
    if motivo_bloque_no_agendable(fecha_nueva, hora_nueva, _ahora_chile()) == "Feriado":
        raise ValueError("No se puede reagendar en un feriado. Elige otro día.")
    marcar_citas_vencidas_atendidas(db, user)
    with db.cursor() as cur:
        # Obtener la cita vigente y su cotización
        cur.execute(
            """
            SELECT ci.id_cita, ci.id_cotizacion, ci.id_tatuador,
                   ci.estado_cita, c.id_tatuador AS cot_tatuador
            FROM public.citas ci
            JOIN public.cotizaciones c ON ci.id_cotizacion = c.id_cotizacion
            WHERE ci.id_cita = %s
            """,
            (id_cita,),
        )
        cita = cur.fetchone()
        if not cita:
            raise ValueError(f"Cita {id_cita} no encontrada.")

        id_cotizacion = cita["id_cotizacion"]

        if id_motivo is None:
            raise ValueError("El motivo de reagendamiento es obligatorio.")

        # Verificar que exista al menos una cita activa de la cotización
        cur.execute(
            """
            SELECT id_cita
            FROM public.citas
            WHERE id_cotizacion = %s
              AND estado_cita IN ('Agendada', 'Reagendada')
            """,
            (id_cotizacion,),
        )
        activas = cur.fetchall()
        if not activas:
            raise ValueError("No hay una cita activa para reagendar.")

        cur.execute(
            """
            SELECT
              (SELECT COALESCE(SUM(monto), 0) FROM public.pagos
                WHERE id_cotizacion = %s AND tipo_pago IN ('Abono', 'Nuevo Abono')) AS total_abonos,
              (SELECT COUNT(*) FROM public.citas
                WHERE id_cotizacion = %s AND es_reagendamiento) AS reagendamientos
            """,
            (id_cotizacion, id_cotizacion),
        )
        uso = cur.fetchone()
        validar_reagendamiento_disponible(uso["total_abonos"], uso["reagendamientos"])

        # Marcar todas las citas activas como Cancelada con el motivo elegido
        cur.execute(
            """
            UPDATE public.citas
            SET estado_cita = 'Cancelada', id_motivo = %s
            WHERE id_cotizacion = %s
              AND estado_cita IN ('Agendada', 'Reagendada')
            """,
            (id_motivo, id_cotizacion),
        )

        # Insertar nueva cita 'Reagendada' con el motivo elegido
        cur.execute(
            """
            INSERT INTO public.citas
                (id_cotizacion, fecha_cita, hora_bloque, id_tatuador,
                 id_motivo, estado_cita, es_reagendamiento)
            VALUES (%s, %s, %s, %s, %s, 'Reagendada', true)
            RETURNING id_cita
            """,
            (
                id_cotizacion, nueva_fecha, nueva_hora,
                cita["id_tatuador"], id_motivo,
            ),
        )
        nueva = cur.fetchone()

        _actualizar_estado_caja(cur, id_cotizacion)

        # Validar motivo de reagendamiento y límite de 1 reagendamiento por abono
        try:
            cur.execute(
                """
                SELECT descripcion FROM public.motivos WHERE id_motivo = %s
                """,
                (id_motivo,),
            )
            motivo_row = cur.fetchone()
            if (
                motivo_row
                and motivo_row.get("descripcion")
                not in ("Cliente no asistió", "Reprogramación por cliente")
            ):
                raise ValueError(
                    "Motivo de reagendamiento no válido. "
                    "Debe ser 'Cliente no asistió' o 'Reprogramación por cliente'."
                )

        except ValueError:
            raise
        except Exception:
            pass

        db.commit()
        return {"id_cita": nueva["id_cita"], "id_cita_anterior": id_cita}


def cancelar_cita(db, id_cita, id_motivo, user):
    id_usuario = user.get("id_usuario")
    marcar_citas_vencidas_atendidas(db, user)
    with db.cursor() as cur:
        # Verificar que la cita exista y el usuario tenga acceso
        cur.execute(
            """
            SELECT ci.id_cita, ci.estado_cita, c.id_tatuador
            FROM public.citas ci
            JOIN public.cotizaciones c ON ci.id_cotizacion = c.id_cotizacion
            WHERE ci.id_cita = %s
            """,
            (id_cita,),
        )
        cita = cur.fetchone()
        if not cita:
            raise ValueError(f"Cita {id_cita} no encontrada.")

        user_rol = user.get("rol")
        if user_rol != "dueno" and cita["id_tatuador"] != id_usuario:
            raise ValueError("No tienes permiso para cancelar esta cita.")

        if cita["estado_cita"] not in ("Agendada", "Reagendada"):
            raise ValueError("Solo se puede cancelar una cita activa.")

        validar_motivo_requerido("Cancelada", id_motivo)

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


def marcar_atendida(db, id_cita, user):
    id_usuario = user.get("id_usuario")
    user_rol = user.get("rol")
    with db.cursor() as cur:
        cur.execute(
            """
            SELECT ci.id_cita, ci.estado_cita, c.id_tatuador
            FROM public.citas ci
            JOIN public.cotizaciones c ON ci.id_cotizacion = c.id_cotizacion
            WHERE ci.id_cita = %s
            """,
            (id_cita,),
        )
        cita = cur.fetchone()
        if not cita:
            raise ValueError(f"Cita {id_cita} no encontrada.")

        if user_rol != "dueno" and cita["id_tatuador"] != id_usuario:
            raise ValueError("No tienes permiso para marcar esta cita como atendida.")

        if cita["estado_cita"] not in ("Agendada", "Reagendada"):
            raise ValueError(
                "Solo se puede marcar como atendida una cita activa "
                f"(Agendada o Reagendada). Estado actual: '{cita['estado_cita']}'"
            )

        cur.execute(
            """
            UPDATE public.citas
            SET estado_cita = 'Atendida'
            WHERE id_cita = %s
            RETURNING id_cita
            """,
            (id_cita,),
        )
        row = cur.fetchone()
        db.commit()
        return {"id_cita": row["id_cita"]}
