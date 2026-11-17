"""Pruebas de reglas de negocio críticas (equivalentes a triggers/constraints de BD).

Estas pruebas validan la lógica que los triggers de Supabase deberían aplicar,
sin necesidad de conectar a la base de datos real.
"""
import pytest

# --- Reglas de estado_caja (tabla 1.4 de ARCHITECTURE.md) ---

TRANSICIONES_PERMITIDAS = {
    "Solo cotizando": {"Abono pendiente", "Cancelado"},
    "Abono pendiente": {"Abonado/confirmado", "Cancelado"},
    "Abonado/confirmado": {"Finalizado", "Cancelado"},
    "Finalizado": set(),
    "Cancelado": set(),
}


def transicion_valida(origen, destino):
    return destino in TRANSICIONES_PERMITIDAS.get(origen, set())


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


# --- Reglas de abono mínimo ---

ABONO_MINIMO = 20000


def abono_valido(tipo_pago, monto):
    if tipo_pago in ("Abono", "Nuevo Abono"):
        return monto >= ABONO_MINIMO
    if tipo_pago == "Saldo":
        return monto > 0
    return False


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


# --- Reglas de cálculo de saldo pendiente ---

def calcular_saldo_pendiente(monto_cotizado, pagos):
    return monto_cotizado - sum(p for p in pagos if p is not None)


def test_calculo_saldo_pendiente():
    assert calcular_saldo_pendiente(50000, [20000, 10000]) == 20000
    assert calcular_saldo_pendiente(50000, []) == 50000
    assert calcular_saldo_pendiente(50000, [50000]) == 0
    assert calcular_saldo_pendiente(50000, [20000, None, 10000]) == 20000


# --- Reglas de reagendamiento (máximo 1 por abono de $20.000) ---

def reagendamiento_disponible(total_abonos, total_reagendamientos_previos):
    abonos_enteros = int(total_abonos // ABONO_MINIMO)
    return total_reagendamientos_previos < abonos_enteros


@pytest.mark.parametrize(
    "total_abonos,reagendamientos_previos,esperado",
    [
        (0, 0, False),      # sin abonos, no hay reagendamiento cubierto
        (20000, 0, True),   # 1 abono, 0 reagendamientos -> disponible
        (20000, 1, False),  # 1 abono, 1 reagendamiento previo -> no disponible
        (40000, 1, True),   # 2 abonos, 1 reagendamiento previo -> disponible (1 queda)
        (40000, 2, False),  # 2 abonos, 2 reagendamientos previos -> no disponible
        (60000, 2, True),   # 3 abonos, 2 reagendamientos previos -> disponible
    ],
)
def test_regla_reagendamiento_por_abono(total_abonos, reagendamientos_previos, esperado):
    assert reagendamiento_disponible(total_abonos, reagendamientos_previos) == esperado


# --- Reglas de agenda única por tatuador ---

def bloque_disponible(citas_existentes, nueva_fecha, nuevo_bloque, nuevo_tatuador, id_cita_excluir=None):
    for cita in citas_existentes:
        if cita["id_tatuador"] != nuevo_tatuador:
            continue
        if cita["fecha_cita"] != nueva_fecha:
            continue
        if cita["hora_bloque"] != nuevo_bloque:
            continue
        if cita["estado_cita"] not in ("Agendada", "Reagendada"):
            continue
        if id_cita_excluir is not None and cita["id_cita"] == id_cita_excluir:
            continue
        return False
    return True


@pytest.mark.parametrize("estado_activo", ["Agendada", "Reagendada"])
def test_agenda_unica_por_tatuador(estado_activo):
    citas = [
        {"id_cita": "c1", "fecha_cita": "2025-01-15", "hora_bloque": "10:00:00",
         "id_tatuador": "tat-1", "estado_cita": estado_activo},
    ]

    # Mismo tatuador, misma fecha y bloque -> NO disponible
    assert bloque_disponible(citas, "2025-01-15", "10:00:00", "tat-1") is False

    # Distinto tatuador, misma fecha y bloque -> disponible (simultaneidad permitida)
    assert bloque_disponible(citas, "2025-01-15", "10:00:00", "tat-2") is True

    # Mismo tatuador, distinta fecha -> disponible
    assert bloque_disponible(citas, "2025-01-16", "10:00:00", "tat-1") is True

    # Mismo tatuador, mismo fecha, distinto bloque -> disponible
    assert bloque_disponible(citas, "2025-01-15", "13:00:00", "tat-1") is True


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
    ("+5691234", False),     # 7 digitos (menos de 8)
    ("+56912345678901234", False),  # 17 digitos (mas de 15)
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

ESTADOS_CITA = {"Agendada", "Reagendada", "Cancelada", "Atendida"}


def motivo_requerido(estado_cita, id_motivo):
    if estado_cita in ("Cancelada", "Reagendada"):
        return id_motivo is not None
    return True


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
