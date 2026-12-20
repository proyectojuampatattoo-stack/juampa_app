from app.core.database import get_db_connection


def obtener_kpis(db, current_user):
    with db.cursor() as cur:
        cur.execute("SELECT * FROM public.vw_dashboard_kpis")
        kpis = dict(cur.fetchone())
        cur.execute(
            "SELECT COUNT(*) AS reagendamientos FROM public.citas WHERE estado_cita = 'Reagendada'"
        )
        kpis["reagendamientos"] = cur.fetchone()["reagendamientos"]
        return kpis


def obtener_embudo(db, current_user):
    with db.cursor() as cur:
        cur.execute(
            "SELECT estado_caja, COUNT(*) AS cantidad "
            "FROM public.cotizaciones GROUP BY estado_caja "
            "ORDER BY cantidad DESC, estado_caja"
        )
        return cur.fetchall()


def obtener_proximas_sesiones(db, current_user):
    filtro, params = _filtro_tatuador(current_user)
    with db.cursor() as cur:
        cur.execute(
            """
            SELECT ci.id_cita, ci.id_cotizacion, ci.fecha_cita, ci.hora_bloque,
                   ci.estado_cita, c.monto_cotizado, c.estado_caja,
                   cli.nombre AS cliente_nombre, cli.apellido AS cliente_apellido,
                   u.nombre AS responsable_nombre
            FROM public.citas ci
            JOIN public.cotizaciones c ON ci.id_cotizacion = c.id_cotizacion
            JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
            LEFT JOIN public.usuarios u ON ci.id_tatuador = u.id_usuario
              WHERE ci.fecha_cita >= CURRENT_DATE
                AND ci.estado_cita IN ('Agendada', 'Reagendada')
                """ + filtro + """
            ORDER BY ci.fecha_cita, ci.hora_bloque
            """,
            params,
        )
        return cur.fetchall()


def obtener_seguimientos(db, current_user):
    filtro, params = _filtro_tatuador(current_user)

    with db.cursor() as cur:
        cur.execute(
            """
            SELECT c.id_cotizacion, cli.nombre AS cliente_nombre,
                   cli.apellido AS cliente_apellido, cli.telefono,
                   c.monto_cotizado, c.estado_caja, c.created_at,
                   (CURRENT_DATE - c.created_at::date) AS dias_sin_abono,
                   r.id_reactivacion
            FROM public.cotizaciones c
            JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
            JOIN public.reactivaciones r ON r.id_cotizacion = c.id_cotizacion
              AND r.tipo_mensaje = 'Reactivacion Cotizacion'
              AND r.fecha_confirmado_envio IS NULL
              AND r.id_motivo_cierre IS NULL
            WHERE c.estado_caja IN ('Solo cotizando', 'Abono pendiente')
              AND (CURRENT_DATE - c.created_at::date) > 3
              """ + filtro + """
            ORDER BY dias_sin_abono DESC
            """,
            params,
        )
        cotizaciones_sin_abono = cur.fetchall()

        cur.execute(
            """
            SELECT r.id_reactivacion, r.id_cotizacion, r.tipo_mensaje,
                   r.fecha_generacion, r.fecha_confirmado_envio,
                   c.monto_cotizado, c.estado_caja,
                   cli.nombre AS cliente_nombre, cli.apellido AS cliente_apellido,
                    cli.telefono, ci.fecha_cita, ci.hora_bloque,
                    u.nombre AS responsable_nombre
            FROM public.reactivaciones r
            JOIN public.cotizaciones c ON r.id_cotizacion = c.id_cotizacion
            JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
            JOIN public.citas ci ON ci.id_cotizacion = c.id_cotizacion
              AND ci.estado_cita IN ('Agendada', 'Reagendada')
            LEFT JOIN public.usuarios u ON u.id_usuario = ci.id_tatuador
            WHERE r.tipo_mensaje = 'Recordatorio Dia Previo'
              AND r.fecha_confirmado_envio IS NULL
              AND ci.fecha_cita = CURRENT_DATE + 1
              """ + filtro + """
            ORDER BY ci.hora_bloque
            """,
            params,
        )
        recordatorios_manana = cur.fetchall()

        cur.execute(
            """
            SELECT r.id_reactivacion, r.id_cotizacion, r.tipo_mensaje,
                   r.fecha_generacion, r.fecha_confirmado_envio,
                   c.monto_cotizado, c.estado_caja,
                   cli.nombre AS cliente_nombre, cli.apellido AS cliente_apellido,
                   cli.telefono,
                   ci.fecha_cita, ci.hora_bloque,
                   u.nombre AS responsable_nombre
            FROM public.reactivaciones r
            JOIN public.cotizaciones c ON r.id_cotizacion = c.id_cotizacion
            JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
            LEFT JOIN public.citas ci ON ci.id_cotizacion = c.id_cotizacion
              AND ci.estado_cita = 'Atendida'
            LEFT JOIN public.usuarios u ON ci.id_tatuador = u.id_usuario
            WHERE r.tipo_mensaje = 'Encuesta Satisfaccion'
              AND r.fecha_confirmado_envio IS NULL
              AND c.estado_caja = 'Finalizado'
              """ + filtro + """
            ORDER BY r.fecha_generacion
            """,
            params,
        )
        encuestas_pendientes = cur.fetchall()

    return {
        "cotizaciones_sin_abono": cotizaciones_sin_abono,
        "recordatorios_manana": recordatorios_manana,
        "encuestas_pendientes": encuestas_pendientes,
    }


def _filtro_tatuador(current_user):
    if current_user.get("rol") == "dueno":
        return "", ()
    return " AND c.id_tatuador = %s", (current_user.get("id_usuario"),)


def obtener_importes_por_estilo(db, current_user):
    """Devuelve importes agrupados por estilo de tatuaje.

    Para el rol dueño usa la vista vw_importes_por_estilo (sin filtro de tatuador).
    Para el rol tatuador calcula directamente desde cotizaciones y pagos
    filtrando por id_tatuador, ya que la vista no tiene esa columna.
    """
    if current_user.get("rol") == "dueno":
        with db.cursor() as cur:
            cur.execute(
                """
                SELECT estilo, total_cotizaciones, total_cotizado, total_pagado, saldo_pendiente
                FROM public.vw_importes_por_estilo
                WHERE estilo IS NOT NULL
                ORDER BY total_cotizado DESC
                """
            )
            return cur.fetchall()

    id_tatuador = current_user.get("id_usuario")
    with db.cursor() as cur:
        cur.execute(
            """
            SELECT
                t.estilo AS estilo,
                COUNT(DISTINCT c.id_cotizacion) AS total_cotizaciones,
                COALESCE(SUM(c.monto_cotizado), 0) AS total_cotizado,
                COALESCE(SUM(pa.total_pagado), 0) AS total_pagado,
                (COALESCE(SUM(c.monto_cotizado), 0) - COALESCE(SUM(pa.total_pagado), 0)) AS saldo_pendiente
            FROM public.cotizaciones c
            LEFT JOIN public.tatuajes t ON c.id_tatuaje = t.id_tatuaje
            LEFT JOIN (
                SELECT id_cotizacion, COALESCE(SUM(monto), 0) AS total_pagado
                FROM public.pagos
                GROUP BY id_cotizacion
            ) pa ON c.id_cotizacion = pa.id_cotizacion
            WHERE c.id_tatuador = %s
              AND c.estado_caja <> 'Cancelado'
              AND t.estilo IS NOT NULL
            GROUP BY t.estilo
            ORDER BY total_cotizado DESC
            """,
            (id_tatuador,),
        )
        return cur.fetchall()
