"""Pruebas de integración contra Supabase (requieren base de datos real).

Estas pruebas se ejecutan solo si SUPABASE_DB_URL está configurada y accesible.
De lo contrario, se skippean automáticamente.
"""
import os
from unittest.mock import patch

import pytest

pytest.importorskip("psycopg")

SUPABASE_URL = os.getenv("SUPABASE_DB_URL")


@pytest.fixture
def db_conn():
    if not SUPABASE_URL:
        pytest.skip("SUPABASE_DB_URL no configurada")
    import psycopg

    conn = psycopg.connect(SUPABASE_URL)
    try:
        conn.execute("SET TRANSACTION READ ONLY")
        yield conn
    finally:
        conn.close()


@pytest.mark.integration
def test_tablas_existen(db_conn):
    cur = db_conn.cursor()
    cur.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema='public'"
    )
    tablas = {r[0] for r in cur.fetchall()}
    esperadas = {
        "usuarios", "clientes", "tatuajes", "motivos", "cotizaciones",
        "citas", "pagos", "reactivaciones",
    }
    faltantes = esperadas - tablas
    assert not faltantes, f"Faltan tablas: {faltantes}"


@pytest.mark.integration
def test_vistas_existen(db_conn):
    cur = db_conn.cursor()
    cur.execute(
        "SELECT table_name FROM information_schema.views WHERE table_schema='public'"
    )
    vistas = {r[0] for r in cur.fetchall()}
    esperadas = {
        "vw_reporte_cotizaciones", "vw_dashboard_kpis", "vw_importes_por_estilo",
        "vw_agenda_tatuador", "vw_cotizaciones_seguimiento", "vw_historial_pagos",
    }
    faltantes = esperadas - vistas
    assert not faltantes, f"Faltan vistas: {faltantes}"


@pytest.mark.integration
def test_funciones_existen(db_conn):
    cur = db_conn.cursor()
    cur.execute(
        "SELECT proname FROM pg_proc p "
        "JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='public'"
    )
    funciones = {r[0] for r in cur.fetchall()}
    esperadas = {
        "fn_validar_transicion_estado_caja",
        "fn_validar_reagendamiento_disponible",
        "fn_calcular_saldo_pendiente",
        "fn_bloque_disponible",
    }
    faltantes = esperadas - funciones
    assert not faltantes, f"Faltan funciones: {faltantes}"


@pytest.mark.integration
def test_triggers_existen(db_conn):
    cur = db_conn.cursor()
    cur.execute("SELECT tgname FROM pg_trigger WHERE NOT tgisinternal")
    triggers = {r[0] for r in cur.fetchall()}
    esperados = {
        "trg_validar_transicion_estado_caja",
        "trg_validar_reagendamiento_disponible",
    }
    faltantes = esperados - triggers
    assert not faltantes, f"Faltan triggers: {faltantes}"


@pytest.mark.integration
def test_rls_activado_en_todas_las_tablas(db_conn):
    cur = db_conn.cursor()
    cur.execute(
        "SELECT c.relname FROM pg_class c "
        "JOIN pg_namespace n ON n.oid=c.relnamespace "
        "WHERE n.nspname='public' AND c.relkind='r' AND NOT c.relrowsecurity"
    )
    sin_rls = [r[0] for r in cur.fetchall()]
    assert not sin_rls, f"RLS desactivado en: {sin_rls}"


@pytest.mark.integration
def test_indice_agenda_unica(db_conn):
    cur = db_conn.cursor()
    cur.execute(
        "SELECT indexdef FROM pg_indexes WHERE indexname='idx_citas_agenda_unica_activa'"
    )
    fila = cur.fetchone()
    assert fila is not None, "Falta el índice idx_citas_agenda_unica_activa"
    assert "id_tatuador" in fila[0], "El índice debe incluir id_tatuador"


@pytest.mark.integration
def test_motivos_semilla(db_conn):
    cur = db_conn.cursor()
    cur.execute("SELECT COUNT(*) FROM public.motivos")
    n = cur.fetchone()[0]
    assert n == 5, f"Se esperaban 5 motivos, hay {n}"


@pytest.mark.integration
def test_usuarios_existen(db_conn):
    cur = db_conn.cursor()
    cur.execute("SELECT COUNT(*) FROM public.usuarios")
    n = cur.fetchone()[0]
    assert n > 0, "No hay usuarios registrados (crea al dueño primero)"
