from pathlib import Path

p = Path('frontend/streamlit/vistas/cotizacion.py')
lineas = p.read_text(encoding='utf-8').splitlines(keepends=True)

inicio = None
fin = None
for i, l in enumerate(lineas):
    if 'cotizacion_estado == "crear"' in l:
        inicio = i
    if inicio is not None and 'cotizacion_estado == "ficha"' in l:
        fin = i
        break

if inicio is None or fin is None:
    print('No se encontró el bloque crear/ficha')
else:
    print(f'Bloque encontrado: líneas {inicio+1} a {fin}')
    for i in range(inicio, fin):
        l = lineas[i]
        if l.strip() and l.startswith('    '):
            lineas[i] = l[4:]
    p.write_text(''.join(lineas), encoding='utf-8')
    print('Indentación corregida')
