"""Validador de pagos: abono mínimo y reglas de monto."""

ABONO_MINIMO = 20000

TIPOS_PAGO_VALIDOS = {"Abono", "Saldo", "Nuevo Abono"}


def abono_valido(tipo_pago, monto):
    """Devuelve True si el monto es válido para el tipo de pago dado."""
    if tipo_pago not in TIPOS_PAGO_VALIDOS:
        return False
    if tipo_pago in ("Abono", "Nuevo Abono"):
        return monto >= ABONO_MINIMO
    if tipo_pago == "Saldo":
        return monto > 0
    return False


def validar_abono(tipo_pago, monto):
    """Valida que el monto cumpla el mínimo para abonos.

    Raises:
        ValueError: si el monto es insuficiente.
    """
    if tipo_pago not in TIPOS_PAGO_VALIDOS:
        raise ValueError(f"Tipo de pago inválido: '{tipo_pago}'")
    if tipo_pago in ("Abono", "Nuevo Abono") and monto < ABONO_MINIMO:
        raise ValueError(
            f"El abono mínimo es ${ABONO_MINIMO:,}. Recibido: ${monto:,}."
        )
    if tipo_pago == "Saldo" and monto <= 0:
        raise ValueError("El monto de saldo debe ser mayor a 0.")
    return True
