import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCHEMA = (ROOT / "Database" / "schema.sql").read_text(encoding="utf-8")
MIGRATION = (
    ROOT / "Database" / "migrations" / "005_reagendamiento_historial.sql"
).read_text(encoding="utf-8")


def test_migration_es_transaccional():
    assert MIGRATION.strip().startswith("BEGIN;")
    assert MIGRATION.strip().endswith("COMMIT;")


def test_migration_agrega_columna_idempotente():
    assert "ADD COLUMN IF NOT EXISTS es_reagendamiento" in MIGRATION


def test_funcion_cuenta_el_historial_de_reagendamientos():
    funcion = re.search(
        r"CREATE OR REPLACE FUNCTION public\.fn_validar_reagendamiento_disponible\(\)(.*?)\$\$ LANGUAGE plpgsql;",
        MIGRATION,
        flags=re.DOTALL,
    )
    assert funcion is not None
    assert "es_reagendamiento" in funcion.group(0)
    assert "id_cita <> NEW.id_cita" in funcion.group(0)


def test_schema_agrega_marca_a_citas():
    bloque = re.search(
        r"CREATE TABLE public\.citas\b(.*?)\n\);",
        SCHEMA,
        flags=re.DOTALL,
    )
    assert bloque is not None
    assert "es_reagendamiento boolean NOT NULL DEFAULT false" in bloque.group(0)