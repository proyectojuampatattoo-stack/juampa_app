"""conftest.py - Fixtures compartidos para pruebas de juampa_app.

Provee objetos mock para los servicios de backend sin tocar la base de datos real.
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock

"""Carga backend/.env para que las pruebas de integración encuentren SUPABASE_DB_URL."""
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[2]
load_dotenv(RAIZ / "backend" / ".env")

import pytest

# Asegurar que se importe el paquete backend.app
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))


@pytest.fixture
def mock_db():
    """Conexión a base de datos mock (cursor + commit)."""
    conn = MagicMock()
    cur = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    conn.cursor.return_value.__exit__.return_value = False
    return conn, cur


@pytest.fixture
def usuario_dueno():
    return {"id_usuario": "11111111-1111-1111-1111-111111111111", "rol": "dueno", "nombre": "Juan Pablo"}


@pytest.fixture
def usuario_tatuador():
    return {"id_usuario": "22222222-2222-2222-2222-222222222222", "rol": "tatuador", "nombre": "Tatuadora"}


@pytest.fixture
def datos_cliente():
    return MagicMock(
        nombre="Juan",
        apellido="Perez",
        telefono="+56912345678",
        correo="juan@email.com",
        instagram="@juan",
        sexo="Hombre",
        edad=25,
        ciudad="Coquimbo",
        medio_contacto="WhatsApp",
    )


@pytest.fixture
def datos_tatuaje():
    return MagicMock(
        estilo="Tradicional",
        categoria="Color",
        zona_cuerpo="Brazo",
        tamano="Mediano (5-15cm)",
    )


@pytest.fixture
def datos_cotizacion():
    return MagicMock(
        id_cliente="aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        id_tatuaje="bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
        id_tatuador="22222222-2222-2222-2222-222222222222",
        monto_cotizado=50000,
        estado_caja="Solo cotizando",
        observaciones="Prueba",
        resultado_encuesta=None,
    )


@pytest.fixture
def datos_pago():
    return MagicMock(
        id_cotizacion="cccccccc-cccc-cccc-cccc-cccccccccccc",
        monto=20000,
        tipo_pago="Abono",
    )


@pytest.fixture
def datos_cita():
    return MagicMock(
        id_cotizacion="cccccccc-cccc-cccc-cccc-cccccccccccc",
        fecha_cita="2025-01-15",
        hora_bloque="10:00:00",
        id_tatuador="22222222-2222-2222-2222-222222222222",
        id_motivo=None,
        estado_cita="Agendada",
    )
