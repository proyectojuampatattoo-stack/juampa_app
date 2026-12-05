from app.core.database import get_db_connection
from app.validators.pagos import validar_abono
from app.validators.estado_caja import (
    transicion_valida,
    validar_transicion_estado_caja,
)


def registrar_pago(db, datos, id_usuario):
    """Registra un pago y avanza el estado_caja de la cotización si corresponde.

    Reglas:
      - Valida monto mínimo con validar_abono.
      - Si tipo_pago es 'Abono' o 'Nuevo Abono' y la cotización está en
        'Solo cotizando', pasa a 'Abono pendiente'.
      - Si tipo_pago es 'Saldo' y la cotización está en 'Abono pendiente'
        o 'Abonado/confirmado', pasa a 'Finalizado' (si el saldo cubre el monto).
    """
    validar_abono(datos.tipo_pago, datos.monto)

    with db.cursor() as cur:
        # Obtener estado actual, monto y pagos previos de la cotización
        cur.execute(
            """
            SELECT estado_caja, monto_cotizado,
                   (SELECT COALESCE(SUM(monto), 0) FROM public.pagos
                    WHERE id_cotizacion = %s) AS total_pagado_previo
            FROM public.cotizaciones
            WHERE id_cotizacion = %s
            """,
            (datos.id_cotizacion, datos.id_cotizacion),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Cotización {datos.id_cotizacion} no encontrada.")

        estado_actual = row["estado_caja"]
        monto_cotizado = row["monto_cotizado"]
        saldo = monto_cotizado - row["total_pagado_previo"]
        if datos.monto > saldo:
            saldo_formateado = f"{saldo:,.0f}".replace(",", ".")
            raise ValueError(
                f"El pago no puede superar el saldo pendiente (${saldo_formateado})."
            )

        # Insertar el pago
        cur.execute(
            """
            INSERT INTO public.pagos
                (id_cotizacion, monto, tipo_pago, id_usuario_registra)
            VALUES (%s, %s, %s, %s)
            RETURNING id_pago
            """,
            (datos.id_cotizacion, datos.monto, datos.tipo_pago, id_usuario),
        )
        pago_row = cur.fetchone()

        # Calcular total pagado acumulado (incluyendo este pago)
        cur.execute(
            """
            SELECT COALESCE(SUM(monto), 0) AS total_pagado
            FROM public.pagos
            WHERE id_cotizacion = %s
            """,
            (datos.id_cotizacion,),
        )
        total_pagado = cur.fetchone()["total_pagado"]

        # Transición de estado_caja (paso a paso según tabla 1.4)
        nuevo_estado = estado_actual
        if datos.tipo_pago in ("Abono", "Nuevo Abono"):
            if estado_actual == "Solo cotizando" and total_pagado > 0:
                nuevo_estado = "Abono pendiente"
        elif datos.tipo_pago == "Saldo":
            if estado_actual == "Abono pendiente" and total_pagado >= monto_cotizado:
                nuevo_estado = "Abonado/confirmado"
            elif estado_actual == "Abonado/confirmado" and total_pagado >= monto_cotizado:
                nuevo_estado = "Finalizado"

        if nuevo_estado != estado_actual:
            validar_transicion_estado_caja(estado_actual, nuevo_estado)
            cur.execute(
                """
                UPDATE public.cotizaciones
                SET estado_caja = %s
                WHERE id_cotizacion = %s
                """,
                (nuevo_estado, datos.id_cotizacion),
            )

        db.commit()
        return {"id_pago": pago_row["id_pago"], "estado_caja": nuevo_estado}
