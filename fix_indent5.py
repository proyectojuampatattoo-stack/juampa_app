from pathlib import Path

p = Path('frontend/streamlit/vistas/cotizacion.py')
lineas = p.read_text(encoding='utf-8').splitlines(keepends=True)

# Palabras que abren un bloque (la siguiente línea debe indentarse +4)
ABRE = ('if ', 'elif ', 'else:', 'for ', 'while ', 'try:', 'except ', 'finally:', 'with ', 'def ', 'class ', 'match ')
# Palabras que son el "cuerpo" de un else/elif/except/finally (están al mismo nivel que el if/try anterior)
CIERRE_Y_ABRE = ('else:', 'elif ', 'except ', 'finally:')

# Encontrar el bloque "crear" y "ficha"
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
    print(f"Reformateando líneas {inicio_crear+1} a {fin_crear if fin_crear else len(lineas)}")
    
    fin = fin_crear if fin_crear else len(lineas)
    
    # Nivel de indentación actual (en unidades de 4 espacios)
    nivel = 1  # El elif crear está dentro de def render (nivel 1), así que su cuerpo empieza en nivel 2
    
    for i in range(inicio_crear, fin):
        l = lineas[i]
        stripped = l.strip()
        
        if not stripped:
            continue  # líneas vacías se dejan como están
        
        # Calcular indentación esperada: nivel * 4 espacios
        esperado = nivel * 4
        
        # Reconstruir la línea con la indentación correcta
        lineas[i] = ' ' * esperado + stripped
        
        # Ajustar nivel para la siguiente línea
        if stripped.endswith(':') and not stripped.startswith('#'):
            if stripped.startswith(CIERRE_Y_ABRE):
                # else:/elif:/except:/finally: están al mismo nivel que el bloque anterior
                # Pero como ya aplicamos la indentación, el siguiente nivel es nivel actual
                pass
            else:
                nivel += 1
        elif stripped in ('else:', 'elif ', 'except ', 'finally:'):
            # Estas ya las manejamos arriba con endswith(':')
            pass
        elif stripped.startswith(('return ', 'break', 'continue', 'raise ')):
            pass  # no cambian el nivel
        
        # Detectar cierre de bloque implícito: si la siguiente línea tiene menos indentación,
        # Python lo detecta automáticamente, nosotros solo generamos indentación consistente
    
    p.write_text(''.join(lineas), encoding='utf-8')
    print('Indentación reconstruida')
