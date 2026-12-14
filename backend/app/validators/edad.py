from datetime import date


def calcular_edad(fecha_nacimiento, hoy=None):
    """Calcula la edad cumplida en años a partir de una fecha de nacimiento."""
    if hoy is None:
        hoy = date.today()
    if not isinstance(fecha_nacimiento, date):
        raise ValueError("La fecha de nacimiento debe ser una fecha válida.")
    edad = hoy.year - fecha_nacimiento.year
    if (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day):
        edad -= 1
    return edad


def validar_mayoria_edad(fecha_nacimiento, autorizacion_tutor, hoy=None):
    """Valida que el cliente sea mayor de 18 años o tenga autorización del tutor.

    Raises:
        ValueError: si la fecha es futura o si es menor de 18 sin autorización.
    """
    if hoy is None:
        hoy = date.today()
    if not isinstance(fecha_nacimiento, date):
        raise ValueError("La fecha de nacimiento debe ser una fecha válida.")
    if fecha_nacimiento > hoy:
        raise ValueError("La fecha de nacimiento no puede ser futura.")
    if calcular_edad(fecha_nacimiento, hoy) < 18 and not autorizacion_tutor:
        raise ValueError(
            "El cliente es menor de 18 años. Registra la autorización del tutor para continuar."
        )
