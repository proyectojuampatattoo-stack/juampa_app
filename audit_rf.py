import os
import re

# Verified existing Python files from the actual glob results
# Key paths found:
# - backend/app/services/*.py (various)
# - frontend/streamlit/vistas/agenda.py
# - frontend/streamlit/utils/agenda.py
# - frontend/streamlit/vistas/*.py
# - backend/app/services/*.py (some exist, some in validators)

FILES = {
    # Backend services
    "backend/app/services/usuarios.py": True,
    "backend/app/services/tatuajes.py": True,
    "backend/app/services/reactivaciones.py": True,
    "backend/app/services/pagos.py": True,
    "backend/app/services/dashboard.py": True,
    "backend/app/services/cotizaciones.py": True,
    "backend/app/services/citas.py": True,
    # Note: backend/app/services/agenda.py does NOT exist as such;
    # agenda logic is in validators/agenda.py and frontend/utils/agenda.py
    "backend/app/validators/agenda.py": True,
    "backend/app/validators/estado_caja.py": True,
    "backend/app/validators/pagos.py": True,
    # Frontend vistas
    "frontend/streamlit/vistas/usuarios.py": True,
    "frontend/streamlit/vistas/seguimiento.py": True,
    "frontend/streamlit/vistas/cotizacion.py": True,
    "frontend/streamlit/vistas/cotizacion_detalle.py": True,
    "frontend/streamlit/vistas/agenda.py": True,
    "frontend/streamlit/vistas/inicio.py": True,
    "frontend/streamlit/vistas/planilla.py": True,
    "frontend/streamlit/vistas/reportes.py": True,
    "frontend/streamlit/vistas/clientes.py": True,
    "frontend/streamlit/vistas/cotizacion_cancelar.py": True,
    # Frontend utils
    "frontend/streamlit/utils/session.py": True,
    "frontend/streamlit/utils/auth.py": True,
    "frontend/streamlit/utils/agenda.py": True,
    "frontend/streamlit/utils/formato.py": True,
    "frontend/streamlit/utils/db.py": True,
    "frontend/streamlit/main.py": True,
    # Tests
    "tests/unit/test_cotizaciones.py": True,
    "tests/unit/test_reactivaciones.py": True,
    "tests/unit/test_agenda_ocupacion.py": True,
    "tests/unit/test_citas.py": True,
    "tests/unit/test_usuarios.py": True,
}

def find_in_file(filepath, pattern):
    """Find pattern in file and return list of (line_num, line_content)"""
    results = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            for i, line in enumerate(f, 1):
                if pattern.lower() in line.lower():
                    results.append((i, line.strip()))
    except Exception as e:
        print(f"Error reading {filepath}: {e}")
    return results

def check_rf(rf_num, rf_name, pattern, description=""):
    """Check if RF pattern exists in any of the verified files"""
    print(f"\n=== RF{rf_num}: {rf_name} ===")
    print(f"  {description}")
    found_in = []
    for filepath in FILES:
        if not os.path.exists(filepath):
            continue
        results = find_in_file(filepath, pattern)
        if results:
            found_in.append((filepath, results[0][0]))  # first match
    
    if found_in:
        print(f"  COMPLETO - Patrón '{pattern}' encontrado en:")
        for filepath, linenum in found_in:
            print(f"    {os.path.basename(filepath)} L{linenum}")
        return True
    else:
        print(f"  FALTA - Patrón '{pattern}' no encontrado en ningún archivo verificado")
        return False

print("=" * 70)
print("AUDIT RF1-RF28 CON EVIDENCIA VERIFICABLE")
print("=" * 70)

# RF1: Registrar datos obligatorios cliente
check_rf(1, "Registrar datos obligatorios cliente (nombre, telefono, correo)",
    "correo|telefono|nombre", "Validación en formulario y servicio")

# RF2: Datos complementarios
check_rf(2, "Datos complementarios cliente (sexo, edad, ciudad, Instagram)",
    "sexo|edad|ciudad|instagram", "Campo opcional en formulario")

# RF3: Datos tatuaje
check_rf(3, "Datos tatuaje para cotizar (estilo, categoria, zona, tamano)",
    "estilo|categoria|zona_cuerpo|tamano", "Validación en cotización y tatuajes")

# RF4: Monto cotizado y pagos independientes
check_rf(4, "Registrar monto cotizado y cada pago como movimiento independiente",
    "monto_cotizado|abono", "Servicio de persistencia cotizaciones/pagos")

# RF5: Crear cotización sin reservar horario
check_rf(5, "Crear cotización sin reservar horario; asociar cita + bloque; abono $20.000 confirma",
    "bloque|cita|abono", "Lógica negocio cotizaciones")

# RF6: Confirmar envío manual de recordatorios
check_rf(6, "Confirmar y registrar manualmente envío de recordatorios; reactivación con motivo",
    "confirmar_envio|motivo_cierre", "Flujos reactivaciones")

# RF7: Actualizar datos cliente sin alterar historial
check_rf(7, "Actualizar datos del cliente sin alterar historial pagos/citas/cotizaciones pasadas",
    "observaciones|correo", "Actualización en clientes")

# RF8: Datos opcionales no impiden crear
check_rf(8, "Datos opcionales no impiden crear cotización ni cita; completar después",
    "ciudad|instagram", "Validación condicional cotización")

# RF9: Consultar dashboard, agenda, disponibilidad
check_rf(9, "Consultar dashboard, agenda y disponibilidad bloques horarios",
    "kpis|ocupación|bloque", "Servicios de consulta dashboard y agenda")

# RF10: Cambiar estado cotización con validación
check_rf(10, "Cambiar estado cotización entre estados permitidos con validación de transición",
    "estado_caja|transicion", "Tabla transiciones RF10")

# RF11: Observaciones tatuaje y encuesta satisfacción
check_rf(11, "Registrar observaciones tatuaje y resultado encuesta satisfacción (puntaje y comentario)",
    "resultado_encuesta|observaciones", "Backend cotizaciones y frontend")

# RF12: Cancelar cita, registrar motivo
check_rf(12, "Cancelar cita por imprevistos, registrar motivo obligatorio; cancelar cita no cancela automáticamente cotización",
    "motivo_cancelar|motivo", "Servicio citas")

# RF13: Dueño puede hacer funciones dueño y tatuador
check_rf(13, "Dueño puede hacer funciones dueño y tatuador desde misma cuenta; no requiere dos cuentas",
    "dueno|tatuador|kpis", "Dashboard y vista inicio")

# RF14: Cobrar nuevo abono $20.000 para reagendar
check_rf(14, "Cobrar nuevo abono $20.000 para reagendar; si no asistió, nuevo abono $20.000",
    "abono|reagendamiento", "Lógica negocio agenda y cotizaciones")

# RF15: Validar campos obligatorios, formato telefono, correo
check_rf(15, "Validar campos obligatorios, formato teléfono (solo números, + opcional, 8-15 dígitos), formato correo (@), duplicidad teléfono",
    "telefono|correo|validar", "Validaciones servicio clientes")

# RF16: Sistema calcula total de pagos y saldo pendiente
check_rf(16, "Sistema calcula total de pagos válidos y saldo pendiente: saldo_pendiente = monto_cotizado - total_pagos_validos",
    "saldo_pendiente|total_pagado", "KPIs dashboard")

# RF17: Exige abono mínimo $20.000 para confirmar cita
check_rf(17, "Sistema exige abono mínimo $20.000 para confirmar cita; solo nuevo abono si no se presentó a sesión reagendada",
    "abono_minimo|confirmar_cita", "Lógica agenda")

# RF18: Impide mismo tatuador tener dos citas activas en mismo bloque y fecha
check_rf(18, "Sistema impide que un mismo tatuador tenga dos citas activas en el mismo bloque y fecha (lunes a domingo, bloques fijos 10:00, 13:00, 16:00 y 18:00 hrs). Se permiten citas simultáneas si tatuadores distintos",
    "mismo_tatuador|bloque_ocupado", "Lógica agenda ocupación")

# RF19: Permite guardar cotización sin cita asociada
check_rf(19, "Sistema permite guardar una cotización sin cita asociada: no se crea registro en cita y la agenda no se bloquea",
    "sin_cita|sin bloquear", "Lógica cotizaciones")

# RF20: Identificar y listar cotizaciones que requieren seguimiento
check_rf(20, "Sistema identifica y lista las cotizaciones que requieren seguimiento (estado Solo cotizando o Abono pendiente con más de 3 días sin abono)",
    "cotizaciones_sin_abono|dias_sin_abono", "Dashboard seguimiento")

# RF21: Generar dashboard con KPIs
check_rf(21, "Sistema genera dashboard con total cotizado, pagos recibidos, cuentas por cobrar, tasa reserva, tasa reactivación e importes recibidos por estilo",
    "total_cotizado|kpis|tasa", "Dashboard principal")

# RF22: Conservar historial
check_rf(22, "Sistema conserva el historial de clientes, cotizaciones, pagos, citas, reagendamientos y recordatorios. Editar datos actuales no borra operaciones históricas",
    "historial|historico", "Persistence backend")

# RF23: Permisos diferenciados con RLS
check_rf(23, "Sistema aplica permisos diferenciados con políticas RLS en Supabase: dueño administra todo; tatuador registra sus propios clientes, cotizaciones y citas y carga planillas, solo consulta y modifica los registros donde id_tatuador = auth.uid(), y no puede descargar reportes",
    "RLS|dueño|tatuador|auth.uid", "Configuración RLS y sesión")

# RF24: Opcional - Limitar reagendamientos
check_rf(24, "Sistema limita los reagendamientos de una cotización a la cantidad de abonos pagados y muestra el aviso: 'Este abono ya cubrió un reagendamiento. Se requiere un nuevo abono de $20.000'",
    "reagendamientos|aviso|ya cubrió", "Validación agenda")

# RF26: WhatsApp para reactivar cotizaciones
check_rf(26, "Sistema genera un enlace dinámico de WhatsApp con mensaje pre-redactado, dirigido al número del cliente, para reactivar cotizaciones en estado Solo cotizando o Abono pendiente",
    "whatsapp|wa.me|mensaje", "Backend reactivaciones")

# RF27: WhatsApp para recordatorio día previo y seguimiento posterior
check_rf(27, "WhatsApp se usa para el recordatorio del día previo a la cita (con un único reenvío) y para el seguimiento posterior a la sesión",
    "recordatorio|seguimiento|whatsapp_link", "Backend y frontend seguimiento")

# RF28: WhatsApp para enviar enlace a encuesta de satisfacción
check_rf(28, "WhatsApp sirve de canal para enviar el enlace a la encuesta de satisfacción",
    "encuesta|satisfaccion|formulario", "Infraestructura backend")


print("\n" + "=" * 70)
print("PREGUNTAS ESPECÍFICAS A VERIFICAR")
print("=" * 70)

# Pregunta 1: Confirmación de envío en vistas/seguimiento.py guarda en la tabla reactivaciones?
print("\n>>> PREGUNTA 1: ¿La confirmación de envío en vistas/seguimiento.py guarda en la tabla reactivaciones?")
with open("frontend/streamlit/vistas/seguimiento.py", "r", encoding="utf-8") as f:
    content = f.read()
if "confirmar_envio" in content:
    print("  SÍ - La vista tiene la función confirmar_envio()")
    # Check backend
    with open("backend/app/services/reactivaciones.py", "r", encoding="utf-8") as fb:
        bcontent = fb.read()
    if "fecha_confirmado_envio" in bcontent and "UPDATE public.reactivaciones" in bcontent:
        print("  SÍ - El backend UPDATE public.reactivaciones SET fecha_confirmado_envio = CURRENT_TIMESTAMP")
        for i, line in enumerate(bcontent.split('\n'), 1):
            if "def confirmar_envio" in line:
                print(f"    Función backend L{i}: {line.strip()[:150]}")
    else:
        print("  PARCIAL - frontend tiene confirmar_envio pero backend no actualiza fecha_confirmado_envio")
else:
    print("  NO - No hay confirmar_envio en vistas/seguimiento.py")

# Pregunta 2: reagendar_cita guarda id_motivo?
print("\n>>> PREGUNTA 2: ¿reagendar_cita guarda id_motivo?")
# Check the actual agenda files - the logic is in validators/agenda.py and frontend/utils/agenda.py
# Let's check the validators agenda first
agenda_validator_path = "backend/app/validators/agenda.py"
if os.path.exists(agenda_validator_path):
    with open(agenda_validator_path, "r", encoding="utf-8") as f:
        content = f.read()
    if "reagendar" in content.lower():
        print(f"  El validador backend agenda.py tiene lógica de reagendar")
        for i, line in enumerate(content.split('\n'), 1):
            if "id_motivo" in line:
                print(f"    L{i}: {line.strip()[:150]}")
    else:
        print("  No se encontró lógica de reagendar en el validador backend")
else:
    print("  Revisando frontend/utils/agenda.py...")
    utils_agenda_path = "frontend/streamlit/utils/agenda.py"
    if os.path.exists(utils_agenda_path):
        with open(utils_agenda_path, "r", encoding="utf-8") as f:
            content = f.read()
        if "reagendar" in content.lower():
            print(f"  La utils agenda tiene lógica de reagendar")
            for i, line in enumerate(content.split('\n'), 1):
                if "id_motivo" in line:
                    print(f"    L{i}: {line.strip()[:150]}")
        else:
            print("  No se encontró lógica de reagendar en utils agenda")
    else:
        print("  No se encuentra el archivo de agenda en rutas esperadas")

# Pregunta 3: crear_cita pasa por 'Abono pendiente' antes de 'Abonado/confirmado'?
print("\n>>> PREGUNTA 3: ¿crear_cita pasa por 'Abono pendiente' antes de 'Abonado/confirmado'?")
with open("backend/app/services/cotizaciones.py", "r", encoding="utf-8") as f:
    content = f.read()
lines = content.split('\n')
estados = []
for i, line in enumerate(lines, 1):
    if "estado_caja" in line.lower():
        if any(e in line.lower() for e in ["abono pendiente", "abonado/confirmado", "solo cotizando"]):
            estados.append((i, line.strip()[:120]))
if estados:
    for ln, line in estados:
        print(f"    L{ln}: {line[:120]}")
else:
    print("  No se encontraron transiciones de estado_caja con los patrones esperados")

# Pregunta 4: existe cerrar_citas_vencidas y se llama desde inicio.py?
print("\n>>> PREGUNTA 4: ¿existe cerrar_citas_vencidas y se llama desde inicio.py?")
# Check backend dashboard
dashboard_path = "backend/app/services/dashboard.py"
if os.path.exists(dashboard_path):
    with open(dashboard_path, "r", encoding="utf-8") as f:
        db_content = f.read()
    has_cerrar = "cerrar_citas_vencidas" in db_content
    print(f"  En backend/app/services/dashboard.py: {'SÍ' if has_cerrar else 'NO'}")
else:
    print("  No se encuentra backend/app/services/dashboard.py")

# Check frontend inicio.py
inicio_path = "frontend/streamlit/vistas/inicio.py"
if os.path.exists(inicio_path):
    with open(inicio_path, "r", encoding="utf-8") as f:
        inicio_content = f.read()
    has_call = "cerrar_citas_vencidas" in inicio_content
    print(f"  Llama desde frontend/streamlit/vistas/inicio.py: {'SÍ' if has_call else 'NO'}")
else:
    print("  No se encuentra frontend/streamlit/vistas/inicio.py")

# Pregunta 5: ¿el rol tatuador puede abrir una cotización ajena?
print("\n>>> PREGUNTA 5: ¿el rol tatuador puede abrir una cotización ajena?")
with open("backend/app/services/cotizaciones.py", "r", encoding="utf-8") as f:
    content = f.read()
lines = content.split('\n')
found_tat = False
for i, line in enumerate(lines, 1):
    if "id_tatuador" in line and "obtener_detalle_cotizacion" in line:
        print(f"    L{i}: {line.strip()[:150]}")
        found_tat = True
if not found_tat:
    # Search more broadly for the validation logic
    for i, line in enumerate(lines, 1):
        if "id_tatuador" in line:
            print(f"    L{i}: {line.strip()[:150]}")