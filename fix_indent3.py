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
    print('No se encontró el bloque')
else:
    # Agregar 4 espacios a todo el cuerpo (inicio+1 hasta fin-1)
    for i in range(inicio + 1, fin):
        if lineas[i].strip():
            lineas[i] = '    ' + lineas[i]
    p.write_text(''.join(lineas), encoding='utf-8')
    print(f'Cuerpo del elif crear desplazado +4 espacios (líneas {inicio+2} a {fin})')
