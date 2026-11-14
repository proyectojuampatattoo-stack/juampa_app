from datetime import date
from app.core.database import get_db_connection


def obtener_reporte_mensual(db, fecha_inicio: date, fecha_fin: date, user):
    with db.cursor() as cur:
        cur.execute(
            """
            SELECT c.id_cotizacion,
                   cli.nombre AS cliente_nombre,
                   cli.apellido AS cliente_apellido,
                   t.estilo, t.zona_cuerpo, t.tamano,
                   u.nombre AS tatuador_nombre,
                   c.monto_cotizado, c.estado_caja,
                   COALESCE(SUM(p.monto), 0) AS total_pagado,
                   (c.monto_cotizado - COALESCE(SUM(p.monto), 0)) AS saldo_pendiente
            FROM public.cotizaciones c
            LEFT JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
            LEFT JOIN public.tatuajes t ON c.id_tatuaje = t.id_tatuaje
            LEFT JOIN public.usuarios u ON c.id_tatuador = u.id_usuario
            LEFT JOIN public.pagos p ON c.id_cotizacion = p.id_cotizacion
            WHERE c.created_at::date >= %s
              AND c.created_at::date <= %s
            GROUP BY c.id_cotizacion, cli.nombre, cli.apellido,
                     t.estilo, t.zona_cuerpo, t.tamano,
                     u.nombre, c.monto_cotizado, c.estado_caja
            ORDER BY c.created_at DESC
            """,
            (fecha_inicio, fecha_fin),
        )
        cotizaciones = cur.fetchall()

        cur.execute(
            """
            SELECT SUM(monto_cotizado) AS total_cotizado,
                   COALESCE(SUM((
                       SELECT COALESCE(SUM(p2.monto), 0)
                       FROM public.pagos p2 WHERE p2.id_cotizacion = c.id_cotizacion
                   )), 0) AS total_pagado
            FROM public.cotizaciones c
            WHERE c.created_at::date >= %s
              AND c.created_at::date <= %s
            """,
            (fecha_inicio, fecha_fin),
        )
        totales = cur.fetchone() or {}

    return {
        "cotizaciones": cotizaciones,
        "total_cotizado": totales.get("total_cotizado") or 0,
        "total_pagado": totales.get("total_pagado") or 0,
    }
