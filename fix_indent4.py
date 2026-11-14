from pathlib import Path

p = Path('frontend/streamlit/vistas/cotizacion.py')
lineas = p.read_text(encoding='utf-8').splitlines(keepends=True)

for i, l in enumerate(lineas):
    if l.strip():  # no tocar líneas vacías
        # Contar espacios iniciales
        espacios = len(l) - len(l.lstrip(' '))
        # Redondear al múltiplo de 4 más cercano (hacia abajo)
        nuevos_espacios = (espacios // 4) * 4
        lineas[i] = ' ' * nuevos_espacios + l.lstrip(' ')

p.write_text(''.join(lineas), encoding='utf-8')
print('Indentación normalizada a múltiplos de 4')
