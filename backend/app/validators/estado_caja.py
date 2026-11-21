"""Validador de transiciones de estado_caja (tabla 1.4 de ARCHITECTURE.md).

Estados:
  - Solo cotizando
  - Abono pendiente
  - Abonado/confirmado
  - Cancelado
  - Finalizado
"""

TRANSICIONES_PERMITIDAS = {
    "Solo cotizando": {"Abono pendiente", "Cancelado"},
    "Abono pendiente": {"Abonado/confirmado", "Cancelado"},
    "Abonado/confirmado": {"Finalizado", "Cancelado"},
    "Finalizado": set(),
    "Cancelado": set(),
}


def transicion_valida(origen, destino):
    """Devuelve True si la transición origen -> destino está permitida."""
    return destino in TRANSICIONES_PERMITIDAS.get(origen, set())


def validar_transicion_estado_caja(origen, destino):
    """Valida una transición de estado_caja.

    Raises:
        ValueError: si la transición no está permitida.
    """
    if not transicion_valida(origen, destino):
        raise ValueError(
            f"Transición no permitida: de '{origen}' a '{destino}'. "
            f"Destinos válidos desde '{origen}': "
            f"{sorted(TRANSICIONES_PERMITIDAS.get(origen, set())) or 'ninguno'}"
        )
    return True
