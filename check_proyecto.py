"""
check_proyecto.py - Diagnóstico de SOLO LECTURA para Juampa Tattoo.
No modifica archivos ni la base de datos.

Uso (desde la raíz de juampa_app, con el .venv activado):
    python check_proyecto.py
"""
import ast
import importlib.util
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
IGNORAR = {".venv", "__pycache__", ".git", "node_modules"}
STREAMLIT_URL = "http://localhost:8501"

resumen = {"ok": 0, "falta": 0, "aviso": 0}


def ok(msg):
    resumen["ok"] += 1
    print(f"  [OK]    {msg}")


def falta(msg):
    resumen["falta"] += 1
    print(f"  [FALTA] {msg}")


def aviso(msg):
    resumen["aviso"] += 1
    print(f"  [AVISO] {msg}")


def titulo(texto):
    print(f"\n=== {texto} ===")


def archivos_py():
    for ruta in RAIZ.rglob("*.py"):
        if not (set(ruta.parts) & IGNORAR):
            yield ruta


# --------------------------------------------------------------------------
# 1. Archivos que la app necesita (según los imports de main.py)
# --------------------------------------------------------------------------
def revisar_archivos():
    titulo("1. Archivos del frontend")
    esperados = [
        "main.py",
        "theme/__init__.py",
        "components/sidebar.py",
        "components/kpi_cards.py",
        "components/tables.py",
        "utils/session.py",
        "utils/db.py",
        "utils/auth.py",
        "utils/navigation.py",
        "vistas/acceso.py",
        "vistas/inicio.py",
        "vistas/cotizacion.py",
        "vistas/agenda.py",
        "vistas/clientes.py",
        "vistas/seguimiento.py",
        "vistas/planilla.py",
        "vistas/reportes.py",
    ]
    frontend_dir = RAIZ / "frontend" / "streamlit"
    existentes = {
        str(r.relative_to(frontend_dir)).replace("\\", "/"): r
        for r in frontend_dir.rglob("*.py")
    }
    for ruta_rel in esperados:
        if ruta_rel in existentes:
            ok(f"{ruta_rel}  ->  {existentes[ruta_rel].relative_to(RAIZ)}")
        else:
            falta(f"{ruta_rel}  (aún no existe)")

    # No deben existir estos archivos (se eliminaron por estar cubiertos por otras vistas)
    prohibidos = ["vistas/consultas.py", "vistas/cotizacion_detalle.py", "vistas/cotizacion_cancelar.py"]
    for ruta_rel in prohibidos:
        if ruta_rel in existentes:
            aviso(f"{ruta_rel}  (ya no debería existir; elimínalo)")


# --------------------------------------------------------------------------
# 2. Errores de sintaxis en todos los .py
# --------------------------------------------------------------------------
def revisar_sintaxis():
    titulo("2. Sintaxis de los archivos .py")
    hay_error = False
    for ruta in archivos_py():
        try:
            ast.parse(ruta.read_text(encoding="utf-8"))
        except SyntaxError as e:
            hay_error = True
            falta(f"{ruta.relative_to(RAIZ)} línea {e.lineno}: {e.msg}")
        except UnicodeDecodeError:
            hay_error = True
            falta(f"{ruta.relative_to(RAIZ)}: guárdalo como UTF-8")
    if not hay_error:
        ok("Ningún archivo tiene errores de sintaxis")

    # set_page_config solo puede llamarse una vez por ejecución
    llamadas = [
        r.relative_to(RAIZ) for r in archivos_py()
        if "frontend" in r.parts and "set_page_config(" in r.read_text(encoding="utf-8", errors="ignore")
    ]
    if len(llamadas) > 1:
        aviso("st.set_page_config aparece en varios archivos; Streamlit da error "
              "si se llama más de una vez. Déjalo solo en main.py:")
        for r in llamadas:
            print(f"           - {r}")


# --------------------------------------------------------------------------
# 3. Paquetes instalados
# --------------------------------------------------------------------------
def revisar_paquetes():
    titulo("3. Paquetes de Python")
    paquetes = {
        "streamlit": "streamlit", "requests": "requests", "pandas": "pandas",
        "openpyxl": "openpyxl", "dotenv": "python-dotenv",
    }
    for modulo, pip_name in paquetes.items():
        if importlib.util.find_spec(modulo):
            ok(pip_name)
        else:
            falta(f"{pip_name}  ->  pip install {pip_name}")
    if importlib.util.find_spec("psycopg2") or importlib.util.find_spec("psycopg"):
        ok("driver de PostgreSQL (psycopg)")
    else:
        falta("driver PostgreSQL  ->  pip install psycopg2-binary")


# --------------------------------------------------------------------------
# 4. Archivos .env (muestra las claves, nunca los valores)
# --------------------------------------------------------------------------
def leer_env(ruta):
    datos = {}
    for linea in ruta.read_text(encoding="utf-8", errors="ignore").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#") and "=" in linea:
            clave, valor = linea.split("=", 1)
            datos[clave.strip()] = valor.strip().strip('"').strip("'")
    return datos


def revisar_env():
    titulo("4. Variables de entorno (.env)")
    envs = [r for r in RAIZ.rglob(".env") if not (set(r.parts) & IGNORAR)]
    todas = {}
    if not envs:
        falta("No hay archivo .env. Copia .env.example a .env y completa los valores")
    for ruta in envs:
        datos = leer_env(ruta)
        todas.update(datos)
        print(f"  {ruta.relative_to(RAIZ)}")
        for clave, valor in datos.items():
            if valor and "[YOUR-PASSWORD]" not in valor:
                ok(f"{clave} = ****")
            else:
                falta(f"{clave} está vacío o con valor de ejemplo")
    gitignore = RAIZ / ".gitignore"
    if gitignore.exists() and ".env" in gitignore.read_text(encoding="utf-8", errors="ignore"):
        ok(".env está en .gitignore (no se sube a GitHub)")
    else:
        falta(".env NO está en .gitignore: agrégalo para no filtrar contraseñas")
    return todas


# --------------------------------------------------------------------------
# 5. Base de datos (solo SELECT)
# --------------------------------------------------------------------------
COLUMNAS = {
    "usuarios": "id_usuario nombre correo rol activo created_at",
    "clientes": "id_cliente nombre apellido telefono correo instagram sexo edad ciudad medio_contacto id_usuario_creador created_at",
    "tatuajes": "id_tatuaje estilo categoria zona_cuerpo tamano",
    "motivos": "id_motivo descripcion",
    "cotizaciones": "id_cotizacion id_cliente id_tatuaje id_tatuador monto_cotizado estado_caja observaciones resultado_encuesta created_at",
    "citas": "id_cita id_cotizacion fecha_cita hora_bloque estado_cita id_motivo id_tatuador created_at",
    "pagos": "id_pago id_cotizacion monto tipo_pago fecha_pago id_usuario_registra",
    "reactivaciones": "id_reactivacion id_cotizacion tipo_mensaje fecha_generacion fecha_confirmado_envio id_usuario_confirma id_motivo_cierre",
}
VISTAS = ("vw_reporte_cotizaciones vw_dashboard_kpis vw_importes_por_estilo "
          "vw_agenda_tatuador vw_cotizaciones_seguimiento vw_historial_pagos").split()
FUNCIONES = ("fn_validar_transicion_estado_caja fn_validar_reagendamiento_disponible "
             "fn_calcular_saldo_pendiente fn_bloque_disponible").split()
TRIGGERS = "trg_validar_transicion_estado_caja trg_validar_reagendamiento_disponible".split()


def revisar_bd(env):
    titulo("5. Base de datos Supabase")
    url = next((env.get(k) or os.getenv(k) for k in
                ("DATABASE_URL", "SUPABASE_DB_URL", "DB_URL", "POSTGRES_URL")
                if env.get(k) or os.getenv(k)), None)
    if not url:
        aviso("No encontré DATABASE_URL en los .env. Revisa cómo se llama la variable "
              "en backend/app/core/database.py y agrégala aquí si hace falta")
        return
    try:
        try:
            import psycopg2 as pg
        except ImportError:
            import psycopg as pg
        conn = pg.connect(url, connect_timeout=10)
    except Exception as e:
        falta(f"No pude conectar a la base: {type(e).__name__}")
        return
    ok("Conexión a Supabase correcta")
    cur = conn.cursor()
    cur.execute("SET TRANSACTION READ ONLY")

    cur.execute("SELECT table_name, column_name FROM information_schema.columns WHERE table_schema='public'")
    existentes = {}
    for tabla, col in cur.fetchall():
        existentes.setdefault(tabla, set()).add(col)
    for tabla, cols in COLUMNAS.items():
        if tabla not in existentes:
            falta(f"tabla {tabla}")
            continue
        faltan = set(cols.split()) - existentes[tabla]
        ok(f"tabla {tabla}") if not faltan else falta(f"tabla {tabla}: faltan {sorted(faltan)}")

    cur.execute("SELECT table_name FROM information_schema.views WHERE table_schema='public'")
    vistas = {r[0] for r in cur.fetchall()}
    for v in VISTAS:
        ok(f"vista {v}") if v in vistas else falta(f"vista {v}")

    cur.execute("SELECT p.proname FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='public'")
    funciones = {r[0] for r in cur.fetchall()}
    for f in FUNCIONES:
        ok(f"función {f}") if f in funciones else falta(f"función {f}")

    cur.execute("SELECT tgname FROM pg_trigger WHERE NOT tgisinternal")
    triggers = {r[0] for r in cur.fetchall()}
    for t in TRIGGERS:
        ok(f"trigger {t}") if t in triggers else falta(f"trigger {t}")

    cur.execute("SELECT indexdef FROM pg_indexes WHERE indexname='idx_citas_agenda_unica_activa'")
    fila = cur.fetchone()
    if fila and "id_tatuador" in fila[0]:
        ok("agenda única por fecha + bloque + tatuador")
    else:
        falta("índice de agenda sin id_tatuador (versión antigua)")

    cur.execute("""SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                   WHERE n.nspname='public' AND c.relkind='r' AND NOT c.relrowsecurity""")
    sin_rls = [r[0] for r in cur.fetchall()]
    ok("RLS activo en todas las tablas") if not sin_rls else falta(f"RLS desactivado en {sin_rls}")

    cur.execute("SELECT COUNT(*) FROM public.motivos")
    n = cur.fetchone()[0]
    ok("5 motivos cargados") if n == 5 else falta(f"motivos: hay {n}, deberían ser 5")

    cur.execute("SELECT COUNT(*) FROM public.usuarios")
    n = cur.fetchone()[0]
    ok(f"{n} usuario(s) registrados") if n else falta("No hay usuarios: crea al dueño en Supabase Auth y en public.usuarios")
    conn.close()


if __name__ == "__main__":
    print("DIAGNÓSTICO JUAMPA TATTOO (solo lectura)")
    revisar_archivos()
    revisar_sintaxis()
    revisar_paquetes()
    env = revisar_env()
    revisar_bd(env)
    try:
        import urllib.request
        with urllib.request.urlopen(STREAMLIT_URL, timeout=5) as r:
            ok(f"Streamlit responde en {STREAMLIT_URL}")
    except Exception:
        aviso(f"Streamlit apagado en {STREAMLIT_URL} (es normal si aún no lo enciendes)")
    titulo("RESUMEN")
    print(f"  OK: {resumen['ok']}   FALTA: {resumen['falta']}   AVISO: {resumen['aviso']}")
    print("  Copia las líneas [FALTA] y [AVISO] y pásamelas para el siguiente paso.")