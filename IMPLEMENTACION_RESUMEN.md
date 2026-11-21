# Implementación de validaciones de rol tatuador en vistas de cotizaciones

## Tabla de permisos por vista y rol

| Vista | Dueño | Tatuador | Cliente |
|-------|-------|----------|---------|
| **cotizacion.py** (wizard de 3 pasos) | Ver y gestionar todas las cotizaciones. En ficha operativa: ver detalle completo. | **Bloqueado**: En ficha operativa, si la cotización no es suya, `obtener_detalle_cotizacion()` retorna None y muestra "Cotización no encontrada". No puede crear cotizaciones ajenas. | Ver solo sus propias cotizaciones en el historial. |
| **cotizacion_detalle.py** (vista de detalle) | Ver detalle completo de cualquier cotización. | **Validado**: Solo puede ver detalle de sus propias cotizaciones (id_tatuador matches). Si intenta ver ajeno, se muestra mensaje "No tienes permiso..." y se vuelve al listado. | No tiene acceso directo (redirigiría a acceso). |
| **cotizacion_cancelar.py** | Cancelar cualquier cotización. | **Validado**: Solo puede cancelar cotizaciones donde sea el id_tatuador. Intento sobre ajeno es rechazado con mensaje de permiso. | No tiene acceso visible. |
| **clientes.py** (gestión de clientes) | Ver todos los clientes y sus cotizaciones. | **Validado**: Al listar pagos de cotizaciones, solo muestra pagos de cotizaciones propias. El resto del cliente sí puede ver sus datos. | Ver sus propios datos y cotizaciones asociadas. |
| **reportes.py** | Generar reportes mensuales completos. | **Bloqueado**: `if not is_dueno()` - solo dueños pueden acceder. | **Bloqueado**: Igual que dueño. |
| **usuarios.py** (gestión de usuarios) | Alta, baja, activación, roles. | **Bloqueado**: `if not is_dueno()` - solo dueños pueden acceder. | **Bloqueado**: Igual que dueño. |

## Cambios realizados

1. **`backend/app/services/cotizaciones.py`**: `obtener_detalle_cotizacion(id_cotizacion, user=None)` ahora:
   - Si `user` es `tatuador` y `id_tatuador` de la cotización ≠ `id_usuario` del usuario → retorna `None`
   - Si `user` es `dueno` → sin restricciones (ver todas)
   - Removido el `ValueError` anterior para roles no-dueno/no-tatuador, ahora retorna `None` en silencio

2. **`frontend/streamlit/vistas/cotizacion.py`**: Pasa `st.session_state.get("user")` a `obtener_detalle_cotizacion()`

3. **`frontend/streamlit/vistas/clientes.py`**: Pasa `st.session_state.get("user")` a `obtener_detalle_cotizacion()` para filtrar pagos

4. **`frontend/streamlit/vistas/cotizacion_detalle.py`**: Agrega validación después de obtener detalle: si user es tatuador y detalle.id_tatuador ≠ user.id_usuario → mostrar error y volver al listado

5. **`frontend/streamlit/vistas/cotizacion_cancelar.py`**: Agrega validación SQL: si user es tatuador, verificar que id_tatuador de la cotización coincida antes de permitir el UPDATE

## Tests unitarios agregados

Se agregaron tests en `tests/unit/test_cotizaciones.py` para el caso de tatuador intentando abrir cotización ajena.