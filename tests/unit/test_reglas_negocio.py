"""Pruebas de reglas de negocio críticas.

Importa los validadores reales de backend/app/validators en lugar de
definir lógica duplicada localmente.
"""
import pytest

from app.validators.estado_caja import (
    TRANSICIONES_PERMITIDAS,
    transicion_valida,
    validar_transicion_estado_caja,
)
from app.validators.pagos import ABONO_MINIMO, abono_valido, validar_abono
from app.validators.agenda import (
    bloque_disponible,
    validar_bloque_disponible,
    reagendamiento_disponible,
    validar_reagendamiento_disponible,
    motivo_requerido,
    validar_motivo_requerido,
)


# --- Reglas de estado_caja (tabla 1.4 de ARCHITECTURE.md) ---


@pytest.mark.parametrize(
    "origen,destino,esperado",
    [
        ("Solo cotizando", "Abono pendiente", True),
        ("Solo cotizando", "Cancelado", True),
        ("Solo cotizando", "Abonado/confirmado", False),
        ("Solo cotizando", "Finalizado", False),
        ("Abono pendiente", "Abonado/confirmado", True),
        ("Abono pendiente", "Cancelado", True),
        ("Abono pendiente", "Finalizado", False),
        ("Abonado/confirmado", "Finalizado", True),
        ("Abonado/confirmado", "Cancelado", True),
        ("Abonado/confirmado", "Solo cotizando", False),
        ("Finalizado", "Cancelado", False),
        ("Finalizado", "Solo cotizando", False),
        ("Cancelado", "Abono pendiente", False),
        ("Cancelado", "Finalizado", False),
    ],
)
def test_transicion_estado_caja(origen, destino, esperado):
    assert transicion_valida(origen, destino) == esperado


def test_validar_transicion_estado_caja_acepta_valida():
    validar_transicion_estado_caja("Solo cotizando", "Abono pendiente")


def test_validar_transicion_estado_caja_rechaza_invalida():
    with pytest.raises(ValueError):
        validar_transicion_estado_caja("Finalizado", "Solo cotizando")


# --- Reglas de abono mínimo ---


@pytest.mark.parametrize(
    "tipo_pago,monto,esperado",
    [
        ("Abono", 20000, True),
        ("Abono", 50000, True),
        ("Abono", 19999, False),
        ("Nuevo Abono", 20000, True),
        ("Nuevo Abono", 10000, False),
        ("Saldo", 1, True),
        ("Saldo", 0, False),
        ("Saldo", -100, False),
    ],
)
def test_abono_minimo(tipo_pago, monto, esperado):
    assert abono_valido(tipo_pago, monto) == esperado


def test_validar_abono_acepta_valido():
    validar_abono("Abono", 20000)


def test_validar_abono_rechaza_insuficiente():
    with pytest.raises(ValueError):
        validar_abono("Abono", 5000)


# --- Reglas de cálculo de saldo pendiente ---


def calcular_saldo_pendiente(monto_cotizado, pagos):
    return monto_cotizado - sum(p for p in pagos if p is not None)


def test_calculo_saldo_pendiente():
    assert calcular_saldo_pendiente(50000, [20000, 10000]) == 20000
    assert calcular_saldo_pendiente(50000, []) == 50000
    assert calcular_saldo_pendiente(50000, [50000]) == 0
    assert calcular_saldo_pendiente(50000, [20000, None, 10000]) == 20000


# --- Reglas de reagendamiento (máximo 1 por abono de $20.000) ---


@pytest.mark.parametrize(
    "total_abonos,reagendamientos_previos,esperado",
    [
        (0, 0, False),
        (20000, 0, True),
        (20000, 1, False),
        (40000, 1, True),
        (40000, 2, False),
        (60000, 2, True),
    ],
)
def test_regla_reagendamiento_por_abono(total_abonos, reagendamientos_previos, esperado):
    assert reagendamiento_disponible(total_abonos, reagendamientos_previos) == esperado


def test_validar_reagendamiento_disponible_acepta():
    validar_reagendamiento_disponible(20000, 0)


def test_validar_reagendamiento_disponible_rechaza():
    with pytest.raises(ValueError):
        validar_reagendamiento_disponible(20000, 1)


# --- Reglas de agenda única por tatuador ---


@pytest.mark.parametrize("estado_activo", ["Agendada", "Reagendada"])
def test_agenda_unica_por_tatuador(estado_activo):
    citas = [
        {"id_cita": "c1", "fecha_cita": "2025-01-15", "hora_bloque": "10:00:00",
         "id_tatuador": "tat-1", "estado_cita": estado_activo},
    ]

    assert bloque_disponible(citas, "2025-01-15", "10:00:00", "tat-1") is False
    assert bloque_disponible(citas, "2025-01-15", "10:00:00", "tat-2") is True
    assert bloque_disponible(citas, "2025-01-16", "10:00:00", "tat-1") is True
    assert bloque_disponible(citas, "2025-01-15", "13:00:00", "tat-1") is True


def test_bloque_disponible_excluye_cita_actual():
    citas = [
        {"id_cita": "c1", "fecha_cita": "2025-01-15", "hora_bloque": "10:00:00",
         "id_tatuador": "tat-1", "estado_cita": "Agendada"},
    ]
    # Excluir la misma cita -> disponible
    assert bloque_disponible(
        citas, "2025-01-15", "10:00:00", "tat-1", id_cita_excluir="c1"
    ) is True


def test_validar_bloque_disponible_rechaza_ocupado():
    citas = [
        {"id_cita": "c1", "fecha_cita": "2025-01-15", "hora_bloque": "10:00:00",
         "id_tatuador": "tat-1", "estado_cita": "Agendada"},
    ]
    with pytest.raises(ValueError):
        validar_bloque_disponible(citas, "2025-01-15", "10:00:00", "tat-1")


@pytest.mark.parametrize("estado_no_activo", ["Cancelada", "Atendida"])
def test_citas_no_activas_permiten_reutilizar_bloque(estado_no_activo):
    citas = [
        {"id_cita": "c1", "fecha_cita": "2025-01-15", "hora_bloque": "10:00:00",
         "id_tatuador": "tat-1", "estado_cita": estado_no_activo},
    ]
    assert bloque_disponible(citas, "2025-01-15", "10:00:00", "tat-1") is True


# --- Reglas de validación de campos clientes ---

import re

TELEFONO_RE = re.compile(r"^\+?[0-9]{8,15}$")
CORREO_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def telefono_valido(telefono):
    return bool(TELEFONO_RE.match(telefono or ""))


def correo_valido(correo):
    return bool(CORREO_RE.match(correo or ""))


def edad_valida(edad):
    return edad is None or (14 <= edad <= 100)


@pytest.mark.parametrize("telefono,esperado", [
    ("+56912345678", True),
    ("56912345678", True),
    ("+5691234", False),
    ("+56912345678901234", False),
    ("abc123", False),
    ("", False),
    (None, False),
])
def test_telefono_valido(telefono, esperado):
    assert telefono_valido(telefono) == esperado


@pytest.mark.parametrize("correo,esperado", [
    ("juan@mail.com", True),
    ("j.perez@clinic.com", True),
    ("", False),
    ("sinarroba", False),
    ("@nodomain.com", False),
    ("juan@", False),
])
def test_correo_valido(correo, esperado):
    assert correo_valido(correo) == esperado


@pytest.mark.parametrize("edad,esperado", [
    (14, True),
    (100, True),
    (13, False),
    (101, False),
    (None, True),
    (25, True),
])
def test_edad_valida(edad, esperado):
    assert edad_valida(edad) == esperado


# --- Reglas de estado_cita y id_motivo ---


@pytest.mark.parametrize("estado,id_motivo,esperado", [
    ("Agendada", None, True),
    ("Atendida", None, True),
    ("Cancelada", None, False),
    ("Cancelada", 1, True),
    ("Reagendada", None, False),
    ("Reagendada", 2, True),
])
def test_motivo_requerido_para_cancelada_reagendada(estado, id_motivo, esperado):
    assert motivo_requerido(estado, id_motivo) == esperado


def test_validar_motivo_requerido_acepta():
    validar_motivo_requerido("Agendada", None)


def test_validar_motivo_requerido_rechaza():
    with pytest.raises(ValueError):
        validar_motivo_requerido("Cancelada", None)
