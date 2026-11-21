import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCHEMA = (ROOT / "Database" / "schema.sql").read_text(encoding="utf-8")
MIGRATION = (
    ROOT / "Database" / "migrations" / "004_encuesta_entero.sql"
).read_text(encoding="utf-8")


def test_migration_es_transaccional_e_idempotente():
    assert MIGRATION.strip().startswith("BEGIN;")
    assert MIGRATION.strip().endswith("COMMIT;")


def test_migration_elimina_vista_reporte():
    assert "DROP VIEW IF EXISTS public.vw_reporte_cotizaciones;" in MIGRATION


def test_migration_quita_default_de_resultado_encuesta():
    assert (
        "ALTER TABLE public.cotizaciones ALTER COLUMN resultado_encuesta DROP DEFAULT;"
        in MIGRATION
    )


def test_migration_cambia_tipo_a_integer_con_case():
    assert "ALTER TABLE public.cotizaciones" in MIGRATION
    assert "ALTER COLUMN resultado_encuesta TYPE integer" in MIGRATION
    assert "USING (" in MIGRATION
    assert "resultado_encuesta ~ '^[1-5]$'" in MIGRATION
    assert "resultado_encuesta::integer" in MIGRATION


def test_migration_agrega_check_si_no_existe():
    assert "cotizaciones_resultado_encuesta_check" in MIGRATION
    assert "resultado_encuesta IS NULL OR resultado_encuesta BETWEEN 1 AND 5" in MIGRATION
    assert "DO $$" in MIGRATION
    assert "pg_constraint" in MIGRATION
    assert "conrelid = 'public.cotizaciones'::regclass" in MIGRATION


def test_migration_recrea_vista_reporte_con_definicion_de_003():
    assert "CREATE VIEW public.vw_reporte_cotizaciones AS" in MIGRATION
    assert "pagos_agregados" in MIGRATION
    assert "citas_agregadas" in MIGRATION
    assert "c.resultado_encuesta" in MIGRATION


def test_schema_tiene_resultado_encuesta_integer_con_check():
    assert "resultado_encuesta integer" in SCHEMA
    assert "resultado_encuesta IS NULL OR resultado_encuesta BETWEEN 1 AND 5" in SCHEMA


def test_schema_no_deja_default_en_resultado_encuesta():
    bloque = re.search(
        r"CREATE TABLE public\.cotizaciones\b(.*?)\n\);",
        SCHEMA,
        flags=re.DOTALL,
    )
    assert bloque is not None
    assert "resultado_encuesta" in bloque.group(0)
    assert "DEFAULT" not in re.search(
        r"resultado_encuesta[^\n,]*", bloque.group(0)
    ).group(0)
