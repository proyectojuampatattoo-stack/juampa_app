from pathlib import Path

p = Path('frontend/streamlit/vistas/cotizacion.py')
lineas = p.read_text(encoding='utf-8').splitlines(keepends=True)

# Líneas 135 a 430 (índices 134 a 429) necesitan +4 espacios
for i in range(134, 430):
    l = lineas[i]
    if l.strip():  # no agregar indentación a líneas vacías
        lineas[i] = '    ' + l

p.write_text(''.join(lineas), encoding='utf-8')
print('Indentación del cuerpo corregida')
