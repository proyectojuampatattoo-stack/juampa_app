#!/usr/bin/env python3
import os
import sys

sys.path.insert(0, 'backend')

print("=== ESTRUCTURA DEL PROYECTO ===")
print()

# Listar directorios clave
print("--- Directorios en backend/app ---")
backend_dir = 'backend/app'
if os.path.exists(backend_dir):
    for item in sorted(os.listdir(backend_dir)):
        item_path = os.path.join(backend_dir, item)
        if os.path.isdir(item_path):
            print(f"  [DIR] {item}")
        else:
            print(f"  [FILE] {item}")
else:
    print("No existe backend/app")

print()
print("--- Archivos de modelos y validators ---")
for root, dirs, files in os.walk('backend/app'):
    # Filtrar solo archivos Python relevantes
    relevant_files = [f for f in files if f.endswith('.py') and not any(x in root for x in ['tests', '.venv', '__pycache__'])]
    py_files = [f for f in files if f.endswith('.py')]
    if py_files:
        # Mostrar solo los primeros niveles o archivos clave
        rel_root = os.path.relpath(root, 'backend/app')
        if rel_root in ['', 'models', 'validators', 'services']:
            print(f"  [{rel_root}]")
            for f in py_files[:10]:  # Limitar a 10 por carpeta
                print(f"    - {f}")
            if len(py_files) > 10:
                print(f"    ... y {len(py_files) - 10} más")

print()
print("=== MODELOS DE BASE DE DATOS ===")
# Intentar importar modelos
try:
    from app.core.database import get_db_connection
    print("  ✓ Conexión a base de datos disponible")
except Exception as e:
    print(f"  ✗ Error: {e}")

print()
print("=== MODELO DE CLIENTES ===")
# Buscar referencias a cliente en los servicios
try:
    from app.services import clientes
    print("  ✓ Módulo clientes disponible")
    # Ver qué tiene el módulo
    import dirlib
    # Listar atributos públicos
    attrs = [a for a in dir(clientes) if not a.startswith('_')]
    print(f"  Atributos principales: {attrs[:20]}")
except ImportError as e:
    print(f"  ⚠ No se puede importar clientes: {e}")

print()
print("=== PERMISOS Y SESSION ===")
# Verificar cómo se manejan los roles
try:
    from app.core.security import get_user_permissions
    print("  ✓ Módulo seguridad disponible")
except ImportError:
    print("  ⚠ No se encontró módulo seguridad")
    
# Ver frontend
print()
print("=== FRONTEND - MENÚ LATERAL ===")
frontend_dir = 'frontend/streamlit'
if os.path.exists(frontend_dir):
    # Buscar archivos de navegación o menú
    for root, dirs, files in os.walk(frontend_dir):
        for file in files:
            if 'nav' in file.lower() or 'menu' in file.lower() or 'later' in file.lower():
                print(f"  Archivo potencial de menú: {os.path.join(root, file)}")
            if 'auth' in file.lower() or 'user' in file.lower():
                print(f"  Archivo de usuario/autenticación: {os.path.join(root, file)}")

print()
print("=== FIN DE INSPECCIÓN ===")