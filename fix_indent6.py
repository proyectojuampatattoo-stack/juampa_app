from pathlib import Path

p = Path('frontend/streamlit/vistas/cotizacion.py')
lineas = p.read_text(encoding='utf-8').splitlines(keepends=True)

# Palabras que abren un bloque indentado
ABRE_BLOQUE = ('if ', 'elif ', 'else:', 'for ', 'while ', 'try:', 'except ', 'finally:', 'with ', 'def ', 'class ', 'match ')
# Palabras que están al mismo nivel que el bloque anterior (cierran y abren)
MISMO_NIVEL = ('else:', 'elif ', 'except ', 'finally:')

# Encontrar el bloque "crear"
inicio_crear = None
fin_crear = None
for i, l in enumerate(lineas):
    if 'cotizacion_estado == "crear"' in l:
        inicio_crear = i
    if inicio_crear is not None and 'cotizacion_estado == "ficha"' in l:
        fin_crear = i
        break

if inicio_crear is None:
    print("No se encontró el bloque crear")
else:
    fin = fin_crear if fin_crear else len(lineas)
    print(f"Reformateando bloque crear: líneas {inicio_crear+1} a {fin}")
    
    # El elif crear está dentro de def render (nivel 1 de indentación = 4 espacios)
    # Su cuerpo empieza en nivel 2 = 8 espacios
    nivel = 2  # nivel en unidades de 4 espacios
    
    for i in range(inicio_crear, fin):
        l = lineas[i]
        stripped = l.strip()
        
        if not stripped:
            continue
        
        # Aplicar indentación esperada
        lineas[i] = ' ' * (nivel * 4) + stripped
        
        # Determinar el nivel para la siguiente línea
        if stripped.startswith(CIERRE_Y_ABRE if False else MISMO_NIVEL):
            # else:/elif:/except:/finally: están al mismo nivel que el if/try que las precede
            # No cambiamos el nivel, ya que la línea actual ya está en el nivel correcto
            pass
        elif stripped.endswith(':') and not stripped.startswith('#'):
            # Línea que abre bloque: siguiente línea va un nivel más profundo
            nivel += 1
    
    p.write_text(''.join(lineas), encoding='utf-8')
    print('Indentación reconstruida')
