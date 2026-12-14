"""Validador de agenda: bloque disponible y reagendamiento por abono."""
from datetime import date, datetime, time
from app.validators.pagos import ABONO_MINIMO

ESTADOS_CITA_ACTIVOS = {"Agendada", "Reagendada"}
ESTADOS_CITA_REQUIEREN_MOTIVO = {"Cancelada", "Reagendada"}


def bloque_disponible(citas_existentes, nueva_fecha, nuevo_bloque, nuevo_tatuador, id_cita_excluir=None):
    """Devuelve True si el bloque horario está libre para el tatuador.

    Args:
        citas_existentes: lista de dicts con claves id_cita, fecha_cita,
                          hora_bloque, id_tatuador, estado_cita.
        id_cita_excluir: id de cita a excluir de la validación (útil en UPDATE).
    """
    for cita in citas_existentes:
        if cita["id_tatuador"] != nuevo_tatuador:
            continue
        if cita["fecha_cita"] != nueva_fecha:
            continue
        if cita["hora_bloque"] != nuevo_bloque:
            continue
        if cita["estado_cita"] not in ESTADOS_CITA_ACTIVOS:
            continue
        if id_cita_excluir is not None and cita["id_cita"] == id_cita_excluir:
            continue
        return False
    return True


def validar_bloque_disponible(citas_existentes, nueva_fecha, nuevo_bloque, nuevo_tatuador, id_cita_excluir=None):
    """Valida que el bloque esté disponible.

    Raises:
        ValueError: si el bloque ya está ocupado.
    """
    if not bloque_disponible(
        citas_existentes, nueva_fecha, nuevo_bloque, nuevo_tatuador, id_cita_excluir
    ):
        raise ValueError(
            f"El bloque {nueva_fecha} {nuevo_bloque} ya está ocupado "
            f"para el tatuador {nuevo_tatuador}."
        )
    return True


def reagendamiento_disponible(total_abonos, total_reagendamientos_previos):
    """Devuelve True si hay un reagendamiento disponible.

    Cada abono de $20.000 cubre un reagendamiento.
    """
    abonos_enteros = int(total_abonos // ABONO_MINIMO)
    return total_reagendamientos_previos < abonos_enteros


def validar_reagendamiento_disponible(total_abonos, total_reagendamientos_previos):
    """Valida que haya un reagendamiento disponible.

    Raises:
        ValueError: si no hay reagendamientos disponibles.
    """
    if not reagendamiento_disponible(total_abonos, total_reagendamientos_previos):
        raise ValueError(
            "Este abono ya cubrió un reagendamiento. "
            "Se requiere un nuevo abono de $20.000."
        )
    return True


def motivo_requerido(estado_cita, id_motivo):
    """Devuelve True si el motivo está presente cuando es requerido."""
    if estado_cita in ESTADOS_CITA_REQUIEREN_MOTIVO:
        return id_motivo is not None
    return True


def validar_motivo_requerido(estado_cita, id_motivo):
    """Valida que el motivo esté presente para Cancelada/Reagendada.

    Raises:
        ValueError: si falta el motivo.
    """
    if not motivo_requerido(estado_cita, id_motivo):
        raise ValueError(
            f"Se requiere id_motivo para citas con estado '{estado_cita}'."
        )
    return True

# Feriados de Chile 2026. Confirmar con el calendario oficial antes de entregar.
FERIADOS = frozenset({
    date(2026, 1, 1), date(2026, 4, 3), date(2026, 4, 4), date(2026, 5, 1),
    date(2026, 5, 21), date(2026, 6, 21), date(2026, 6, 29), date(2026, 7, 16),
    date(2026, 8, 15), date(2026, 9, 18), date(2026, 9, 19), date(2026, 10, 12),
    date(2026, 10, 31), date(2026, 11, 1), date(2026, 12, 8), date(2026, 12, 25),
})


def motivo_bloque_no_agendable(fecha, bloque, ahora):
    """Devuelve 'Feriado', 'Pasado' o None si el bloque se puede ofrecer.

    fecha: date. bloque: 'HH:MM' o 'HH:MM:SS'. ahora: datetime (hora de Chile).
    """
    if fecha in FERIADOS:
        return "Feriado"
    inicio = datetime.combine(fecha, time.fromisoformat(str(bloque)))
    if inicio <= ahora.replace(tzinfo=None):
        return "Pasado"
    return None
