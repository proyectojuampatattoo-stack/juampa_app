import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCHEMA = (ROOT / "Database" / "schema.sql").read_text(encoding="utf-8")
MIGRATION = (
    ROOT / "Database" / "migrations" / "002_limpiar_indices_agenda.sql"
).read_text(encoding="utf-8")


def _table_definition(name):
    match = re.search(
        rf"CREATE TABLE public\.{name}\s*\((.*?)\n\);",
        SCHEMA,
        flags=re.DOTALL,
    )
    assert match is not None
    return match.group(1)


def test_schema_has_one_active_agenda_integrity_index():
    definitions = re.findall(
        r"CREATE UNIQUE INDEX\s+idx_citas_agenda_unica_activa\b.*?;",
        SCHEMA,
        flags=re.DOTALL,
    )

    assert len(definitions) == 1
    normalized = re.sub(r"\s+", " ", definitions[0]).lower()
    assert "on public.citas (fecha_cita, hora_bloque, id_tatuador)" in normalized
    assert "where estado_cita in ('agendada', 'reagendada')" in normalized
    assert "cancelada" not in normalized
    assert "atendida" not in normalized


def test_schema_preserves_one_to_many_foreign_keys():
    relations = (
        ("cotizaciones", "id_cliente"),
        ("citas", "id_cotizacion"),
        ("pagos", "id_cotizacion"),
    )
    for tabla, columna in relations:
        definition = _table_definition(tabla)
        assert re.search(rf"\b{columna}\s+uuid\s+NOT NULL", definition, re.IGNORECASE)
        assert re.search(rf"FOREIGN KEY\s*\({columna}\)", definition, re.IGNORECASE)
        assert not re.search(
            rf"\b{columna}\s+[^,\n]*\bUNIQUE\b|"
            rf"\bUNIQUE\s*\(\s*{columna}\s*\)",
            definition,
            re.IGNORECASE,
        )


def test_agenda_performance_indices_are_non_unique():
    assert re.search(
        r"CREATE INDEX IF NOT EXISTS idx_citas_fecha_bloque\s+"
        r"ON public\.citas\s*\(fecha_cita,\s*hora_bloque\)",
        SCHEMA,
        flags=re.IGNORECASE,
    )
    assert re.search(r"CREATE INDEX idx_citas_fecha\s+ON public\.citas", SCHEMA)
    assert re.search(r"CREATE INDEX idx_citas_tatuador\s+ON public\.citas", SCHEMA)


def test_availability_function_checks_slot_tattooist_and_active_states():
    match = re.search(
        r"CREATE OR REPLACE FUNCTION public\.fn_bloque_disponible\b(.*?)"
        r"\$\$ LANGUAGE plpgsql;",
        SCHEMA,
        flags=re.DOTALL,
    )
    assert match is not None
    function = match.group(1)
    for predicate in (
        "fecha_cita = p_fecha_cita",
        "hora_bloque = p_hora_bloque",
        "id_tatuador = p_id_tatuador",
        "estado_cita IN ('Agendada', 'Reagendada')",
    ):
        assert predicate in function


def test_agenda_migration_is_idempotent_and_transactional():
    assert MIGRATION.strip().startswith("BEGIN;")
    assert MIGRATION.strip().endswith("COMMIT;")
    drops = re.findall(r"^DROP INDEX .*;$", MIGRATION, flags=re.MULTILINE)
    assert len(drops) == 2
    assert all(statement.startswith("DROP INDEX IF EXISTS public.") for statement in drops)
    assert "CREATE UNIQUE INDEX IF NOT EXISTS idx_citas_agenda_unica_activa" in MIGRATION
    assert "CREATE INDEX IF NOT EXISTS idx_citas_fecha_bloque" in MIGRATION
