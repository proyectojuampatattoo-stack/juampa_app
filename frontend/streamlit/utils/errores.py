"""Traducción de errores de psycopg a mensajes literales del Figma.

Convierte códigos de error de PostgreSQL (psycopg.errors) en mensajes
amigables para mostrar en la UI de Streamlit.
"""

import psycopg
from psycopg.errors import (
    CheckViolation,
    UniqueViolation,
    ForeignKeyViolation,
    NotNullViolation,
    UndefinedTable,
    InvalidTextRepresentation,
)


def traducir_error_psycopg(exc):
    """Traduce una excepción de psycopg a un mensaje legible.

    Args:
        exc: Excepción capturada de psycopg.

    Returns:
        str: Mensaje legible para el usuario final.
    """
    pgcode = getattr(exc, "pgcode", None)
    pgerror = getattr(exc, "pgerror", "") or str(exc)

    # --- UniqueViolation: índice único de agenda, teléfono, correo ---
    if isinstance(exc, UniqueViolation) or pgcode == "23505":
        if "idx_citas_agenda_unica_activa" in pgerror or "agenda" in pgerror.lower():
            return (
                "Este horario ya está ocupado por el tatuador. "
                "Selecciona otra fecha o bloque."
            )
        if "telefono" in pgerror.lower():
            return (
                "Este teléfono ya está registrado para otro cliente."
            )
        if "correo" in pgerror.lower():
            return (
                "Este correo ya está registrado para otro cliente."
            )
        return "Ya existe un registro con ese valor único."

    # --- CheckViolation: abono mínimo, CHECK de estados, etc. ---
    if isinstance(exc, CheckViolation) or pgcode == "23514":
        msg_lower = pgerror.lower()
        if "abono" in msg_lower and "mínimo" in msg_lower:
            return "El abono mínimo es $20.000."
        if "transición no permitida" in msg_lower:
            return "No se puede cambiar el estado de la cotización de esa forma."
        if "reagendamiento" in msg_lower:
            return (
                "Este abono ya cubrió un reagendamiento. "
                "Se requiere un nuevo abono de $20.000."
            )
        if "saldo" in msg_lower:
            return "El monto del saldo debe ser mayor a 0."
        if "edad" in msg_lower:
            return "La edad debe ser un n?mero entero entre 14 y 100."
        return "El valor no cumple las reglas de validación."

    # --- ForeignKeyViolation: referencia inexistente ---
    if isinstance(exc, ForeignKeyViolation) or pgcode == "23503":
        if "motivo" in pgerror.lower():
            return "El motivo seleccionado no es válido."
        if "tatuador" in pgerror.lower() or "usuario" in pgerror.lower():
            return "El tatuador seleccionado no existe."
        if "cliente" in pgerror.lower():
            return "El cliente seleccionado no existe."
        if "tatuaje" in pgerror.lower():
            return "El tatuaje seleccionado no existe."
        return "La referencia a un registro relacionado no es válida."

    # --- NotNullViolation: campo obligatorio faltante ---
    if isinstance(exc, NotNullViolation) or pgcode == "23502":
        return "Falta un campo obligatorio. Completa todos los datos requeridos."

    # --- UndefinedTable: tabla no existe ---
    if isinstance(exc, UndefinedTable) or pgcode == "42P01":
        return "Error interno: tabla de base de datos no encontrada."

    # --- InvalidTextRepresentation: UUID mal formado ---
    if isinstance(exc, InvalidTextRepresentation) or pgcode == "22P02":
        return "El identificador proporcionado no tiene un formato válido."

    if isinstance(exc, psycopg.errors.RaiseException):
        return getattr(getattr(exc, "diag", None), "message_primary", None) or str(exc)

    # Mensaje genérico
    return f"Error de base de datos: {pgerror}" or "Ocurrió un error inesperado."


def mensaje_error(exc):
    if isinstance(exc, psycopg.Error):
        return traducir_error_psycopg(exc)
    return str(exc)
