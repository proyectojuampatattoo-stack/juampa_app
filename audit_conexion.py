"""audit_conexion.py (v2) - Auditoría que NO guarda cambios: Supabase <-> servicios Python <-> vistas Streamlit.

Uso (desde la raíz de juampa_app, con el .venv activo):
    python audit_conexion.py
"""
import importlib
import os
import re
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

RAIZ = Path(__file__).resolve().parent
sys.path[:0] = [str(RAIZ / "backend"), str(RAIZ / "frontend" / "streamlit")]
load_dotenv(RAIZ / "backend" / ".env")

res = {"OK": 0, "FALTA": 0, "AVISO": 0}


def log(nivel, msg):
    res[nivel] += 1
    print(f"  [{nivel}] {msg}")


def titulo(t):
    print(f"\n=== {t} ===")


TABLAS = {"usuarios", "clientes", "tatuajes", "motivos", "cotizaciones",
          "citas", "pagos", "reactivaciones", "importacion_filas"}
VISTAS = {"vw_reporte_cotizaciones", "vw_dashboard_kpis", "vw_importes_por_estilo",
          "vw_agenda_tatuador", "vw_cotizaciones_seguimiento", "vw_historial_pagos"}
FUNCIONES = {"fn_validar_transicion_estado_caja", "fn_validar_reagendamiento_disponible",
             "fn_calcular_saldo_pendiente", "fn_bloque_disponible"}
TRIGGERS = {"trg_validar_transicion_estado_caja", "trg_validar_reagendamiento_disponible"}

SERVICIOS = {
    "clientes": ["obtener_clientes", "crear_cliente", "actualizar_cliente"],
    "tatuajes": ["crear_tatuaje"],
    "cotizaciones": ["crear_cotizacion", "obtener_cotizaciones",
                     "obtener_cotizaciones_seguimiento", "obtener_detalle_cotizacion"],
    "citas": ["obtener_citas", "crear_cita", "reagendar_cita", "cancelar_cita"],
    "pagos": ["registrar_pago"],
    "reactivaciones": ["crear_reactivacion"],
    "dashboard": ["obtener_kpis", "obtener_embudo", "obtener_proximas_sesiones",
                  "obtener_seguimientos"],
    "reportes": ["obtener_reporte_mensual"],
    "importacion_planilla": ["preparar_planilla", "previsualizar_planilla", "importar_planilla"],
}
VISTAS_ST = ["acceso", "inicio", "cotizacion", "agenda", "clientes",
             "seguimiento", "planilla", "reportes", "usuarios", "mi_cuenta"]


class ConexionSinCommit:
    """Envuelve la conexión: ignora commit() para que nada quede guardado."""

    def __init__(self, conn):
        self._conn = conn

    def cursor(self, *args, **kwargs):
        return self._conn.cursor(*args, **kwargs)

    def commit(self):
        pass

    def rollback(self):
        self._conn.rollback()

    def __getattr__(self, nombre):
        return getattr(self._conn, nombre)


def conectar():
    return psycopg.connect(os.getenv("SUPABASE_DB_URL"), row_factory=dict_row, connect_timeout=10)


def revisar_bd():
    titulo("1. Supabase: esquema")
    if not os.getenv("SUPABASE_DB_URL"):
        log("FALTA", "SUPABASE_DB_URL no está en backend/.env")
        return False
    try:
        conn = conectar()
    except Exception as e:
        log("FALTA", f"No conecta a la base: {type(e).__name__}")
        return False
    log("OK", "Conexión a Supabase")
    cur = conn.cursor()

    def existentes(sql):
        cur.execute(sql)
        return {list(r.values())[0] for r in cur.fetchall()}

    grupos = [
        ("tabla", TABLAS, "SELECT table_name FROM information_schema.tables WHERE table_schema='public'"),
        ("vista", VISTAS, "SELECT table_name FROM information_schema.views WHERE table_schema='public'"),
        ("función", FUNCIONES, "SELECT p.proname FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='public'"),
        ("trigger", TRIGGERS, "SELECT tgname FROM pg_trigger WHERE NOT tgisinternal"),
    ]
    for nombre, esperados, sql in grupos:
        hay = existentes(sql)
        for e in sorted(esperados):
            log("OK" if e in hay else "FALTA", f"{nombre} {e}")

    cur.execute("SELECT indexdef FROM pg_indexes WHERE indexname='idx_citas_agenda_unica_activa'")
    f = cur.fetchone()
    ok = f and "id_tatuador" in f["indexdef"]
    log("OK" if ok else "FALTA", "índice de agenda (fecha + bloque + tatuador)")

    cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='vw_dashboard_kpis'")
    cols = {r["column_name"] for r in cur.fetchall()}
    for c in ("tasa_reserva", "tasa_reactivacion", "cuentas_por_cobrar",
              "cotizaciones_reservadas", "cotizaciones_total", "reactivadas", "sin_abono_3_dias"):
        log("OK" if c in cols else "FALTA", f"vw_dashboard_kpis.{c} (la usa inicio.py)")
    conn.rollback()
    conn.close()
    return True


def revisar_servicios():
    titulo("2. Servicios Python (backend/app/services)")
    for mod, funcs in SERVICIOS.items():
        try:
            m = importlib.import_module(f"app.services.{mod}")
        except Exception as e:
            log("FALTA", f"no importa app.services.{mod}: {e}")
            continue
        for fn in funcs:
            log("OK" if hasattr(m, fn) else "FALTA", f"{mod}.{fn}")


def revisar_vistas():
    titulo("3. Vistas Streamlit (frontend/streamlit/vistas)")
    for v in VISTAS_ST:
        try:
            m = importlib.import_module(f"vistas.{v}")
            log("OK" if hasattr(m, "render") else "FALTA", f"vistas.{v}.render")
        except Exception as e:
            log("FALTA", f"no importa vistas.{v}: {type(e).__name__}: {e}")

    main_py = RAIZ / "frontend" / "streamlit" / "main.py"
    if main_py.exists():
        for linea in main_py.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r"\s*from vistas\.(\w+) import", linea)
            if m:
                existe = (RAIZ / "frontend" / "streamlit" / "vistas" / f"{m.group(1)}.py").exists()
                log("OK" if existe else "FALTA", f"main.py importa vistas.{m.group(1)}")


def revisar_lecturas(hay_bd):
    titulo("4. Servicios contra la base real (sin guardar cambios)")
    if not hay_bd:
        log("AVISO", "sin conexión, se omite")
        return
    from datetime import date
    from app.services import citas, clientes, cotizaciones, dashboard, reportes

    real = conectar()
    conn = ConexionSinCommit(real)
    try:
        cur = conn.cursor()
        cur.execute("SELECT id_usuario, nombre, rol FROM public.usuarios WHERE rol='dueno' AND activo LIMIT 1")
        u = cur.fetchone()
        if not u:
            log("FALTA", "no hay un usuario dueño activo en public.usuarios")
            return
        user = {"id_usuario": str(u["id_usuario"]), "rol": u["rol"], "nombre": u["nombre"]}
        pruebas = [
            ("clientes.obtener_clientes", lambda: clientes.obtener_clientes(conn, user)),
            ("cotizaciones.obtener_cotizaciones", lambda: cotizaciones.obtener_cotizaciones(conn, user)),
            ("cotizaciones.obtener_cotizaciones_seguimiento", lambda: cotizaciones.obtener_cotizaciones_seguimiento(conn)),
            ("citas.obtener_citas", lambda: citas.obtener_citas(conn, user)),
            ("dashboard.obtener_kpis", lambda: dashboard.obtener_kpis(conn, user)),
            ("dashboard.obtener_embudo", lambda: dashboard.obtener_embudo(conn, user)),
            ("dashboard.obtener_proximas_sesiones", lambda: dashboard.obtener_proximas_sesiones(conn, user)),
            ("dashboard.obtener_seguimientos", lambda: dashboard.obtener_seguimientos(conn, user)),
            ("reportes.obtener_reporte_mensual", lambda: reportes.obtener_reporte_mensual(
                conn, date.today().replace(day=1), date.today(), user)),
        ]
        for nombre, fn in pruebas:
            try:
                fn()
                log("OK", nombre)
            except Exception as e:
                conn.rollback()
                log("FALTA", f"{nombre}: {type(e).__name__}: {str(e)[:120]}")
    finally:
        real.rollback()  # descarta cualquier UPDATE ejecutado durante la prueba
        real.close()


def revisar_codigo():
    titulo("5. Revisión estática del código")
    patrones = [
        (r'st\.error\(f?"DEBUG', "aviso DEBUG visible al usuario"),
        (r"id_motivo\s*=\s*1\b", "id_motivo fijo en 1"),
        (r"cancelar_cita\([^)]*,\s*1\s*,", "cancelar_cita con motivo fijo 1"),
    ]
    for ruta in (RAIZ / "frontend" / "streamlit").rglob("*.py"):
        if ".venv" in ruta.parts:
            continue
        txt = ruta.read_text(encoding="utf-8", errors="ignore")
        for pat, desc in patrones:
            for m in re.finditer(pat, txt):
                linea = txt[:m.start()].count("\n") + 1
                log("AVISO", f"{ruta.relative_to(RAIZ)}:{linea} {desc}")
    carpeta_doc = RAIZ / "Doc"
    if carpeta_doc.exists():
        for ruta in carpeta_doc.glob("*"):
            if ruta.suffix in {".txt", ".md"}:
                txt = ruta.read_text(encoding="utf-8", errors="ignore")
                if re.search(r"postgresql://[^\s:]+:[^\s@\[]+@", txt):
                    log("AVISO", f"{ruta.relative_to(RAIZ)} contiene una contraseña de base de datos; "
                                 "no la subas a GitHub")
    if not (RAIZ / "backend" / ".env").exists():
        log("FALTA", "backend/.env no existe")


if __name__ == "__main__":
    print("AUDITORÍA JUAMPA TATTOO v2 (no guarda cambios)")
    hay_bd = revisar_bd()
    revisar_servicios()
    revisar_vistas()
    revisar_lecturas(hay_bd)
    revisar_codigo()
    titulo("RESUMEN")
    print(f"  OK: {res['OK']}   FALTA: {res['FALTA']}   AVISO: {res['AVISO']}")
    print("  Pásame las líneas [FALTA] y [AVISO] para el siguiente paso.")