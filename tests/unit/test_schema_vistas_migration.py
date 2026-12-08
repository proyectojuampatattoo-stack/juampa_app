import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCHEMA = (ROOT / "Database" / "schema.sql").read_text(encoding="utf-8")
MIGRATION = (
    ROOT / "Database" / "migrations" / "003_corregir_vistas.sql"
).read_text(encoding="utf-8")


def test_migration_es_transaccional_e_idempotente():
    assert MIGRATION.strip().startswith("BEGIN;")
    assert MIGRATION.strip().endswith("COMMIT;")
    assert "DROP VIEW IF EXISTS public.vw_dashboard_kpis;" in MIGRATION
    assert "DROP VIEW IF EXISTS public.vw_reporte_cotizaciones;" in MIGRATION
    assert "DROP VIEW IF EXISTS public.vw_importes_por_estilo;" in MIGRATION
    assert "DROP VIEW IF EXISTS public.vw_historial_pagos;" in MIGRATION
    assert "CREATE VIEW public.vw_reporte_cotizaciones" in MIGRATION
    assert "CREATE VIEW public.vw_dashboard_kpis" in MIGRATION
    assert "CREATE VIEW public.vw_importes_por_estilo" in MIGRATION
    assert "CREATE VIEW public.vw_historial_pagos" in MIGRATION
    assert "CREATE OR REPLACE FUNCTION public.fn_validar_reagendamiento_disponible" in MIGRATION


def test_vw_reporte_cotizaciones_usa_subconsultas_agregadas():
    assert "pagos_agregados" in SCHEMA
    assert "citas_agregadas" in SCHEMA
    assert "LEFT JOIN pagos_agregados" in SCHEMA
    assert "LEFT JOIN citas_agregadas" in SCHEMA
    # No multiplica filas: no hace join directo y no agrupado a pagos ni citas
    assert re.search(
        r"LEFT JOIN public\.pagos\s+p\s+ON c\.id_cotizacion\s*=\s*p\.id_cotizacion",
        SCHEMA,
    ) is None
    assert re.search(
        r"LEFT JOIN public\.citas\s+ci\s+ON c\.id_cotizacion\s*=\s*ci\.id_cotizacion",
        SCHEMA,
    ) is None


def test_vw_dashboard_kpis_contiene_columnas_requeridas():
    for columna in (
        "total_cotizado",
        "total_pagado",
        "cuentas_por_cobrar",
        "tasa_reserva",
        "cotizaciones_total",
        "cotizaciones_reservadas",
        "sin_abono_3_dias",
        "reactivadas",
        "tasa_reactivacion",
    ):
        assert columna in SCHEMA


def test_vw_dashboard_kpis_excluye_cancelado_en_totales():
    assert "WHERE c.estado_caja <> 'Cancelado'" in SCHEMA
    assert "vw_ds_cotizaciones" in SCHEMA


def test_vw_dashboard_kpis_cuentas_por_cobrar_resta():
    assert "vw_ds_cotizaciones" in SCHEMA
    assert "(COALESCE(SUM(d.monto_cotizado), 0) - COALESCE(SUM(d.total_pagado), 0))" in SCHEMA
    assert "COUNT(*) FILTER (WHERE d.estado_caja IN ('Abonado/confirmado', 'Finalizado'))::numeric / COUNT(*)" in SCHEMA


def test_vw_dashboard_kpis_tasa_reactivacion_division():
    assert "tasa_reactivacion" in SCHEMA
    assert "reactivadas_enviadas" in SCHEMA
    assert "rc.reactivadas::numeric / re.reactivadas_enviadas" in SCHEMA


def test_vw_importes_por_estilo_sin_duplicacion():
    assert "pagos_agregados" in SCHEMA
    assert re.search(
        r"LEFT JOIN public\.pagos\s+p\s+ON c\.id_cotizacion\s*=\s*p\.id_cotizacion",
        SCHEMA,
    ) is None


def test_vw_historial_pagos_saldo_acumulado():
    assert "SUM(p.monto) OVER" in SCHEMA
    assert "PARTITION BY p.id_cotizacion" in SCHEMA
    assert "saldo_despues_pago" in SCHEMA


def test_fn_validar_reagendamiento_valida_insert_y_update():
    match = re.search(
        r"CREATE OR REPLACE FUNCTION public\.fn_validar_reagendamiento_disponible\b(.*?)"
        r"\$\$ LANGUAGE plpgsql;",
        SCHEMA,
        flags=re.DOTALL,
    )
    assert match is not None
    funcion = match.group(0)
    assert "TG_OP IN ('INSERT', 'UPDATE')" in funcion
    assert "NEW.estado_cita = 'Reagendada'" in funcion


def test_fn_validar_reagendamiento_excluye_cita_actual_en_update():
    match = re.search(
        r"CREATE OR REPLACE FUNCTION public\.fn_validar_reagendamiento_disponible\b(.*?)"
        r"\$\$ LANGUAGE plpgsql;",
        SCHEMA,
        flags=re.DOTALL,
    )
    assert match is not None
    funcion = match.group(0)
    assert "id_cita <> NEW.id_cita" in funcion
