import psycopg

from utils.errores import mensaje_error


def test_mensaje_error_no_prefija_errores_de_negocio():
    assert mensaje_error(ValueError("x")) == "x"


def test_mensaje_error_traduce_violacion_unica_de_agenda():
    error = psycopg.errors.UniqueViolation(
        "duplicate idx_citas_agenda_unica_activa"
    )

    assert mensaje_error(error).startswith("Este horario ya está ocupado")


def test_mensaje_error_conserva_mensaje_raise_exception():
    mensaje = "Este abono ya cubrió un reagendamiento. Se requiere un nuevo abono de $20.000."
    error = psycopg.errors.RaiseException(mensaje)

    assert mensaje_error(error) == mensaje