# ARCHITECTURE.md - Juampa Tattoo

## 1. Arquitectura Completa del Sistema

### 1.1 Stack Tecnológico
- **Frontend**: Streamlit 1.66.1 (Python) - Interfaz web en modo oscuro, responsive móvil y desktop.
- **Backend**: Python 3.14 con `psycopg` (v3.3.8) para conexión a PostgreSQL.
- **Base de Datos**: Supabase (PostgreSQL cloud) con RLS (Row Level Security), CHECK, NOT NULL, UNIQUE y llaves foráneas.
- **Autenticación**: Supabase Auth (usuarios con `id_usuario`, `correo`, `rol`).
- **Mensajería**: WhatsApp (enlaces dinámicos `wa.me`), correo electrónico opcional.
- **Exportación**: Excel/Google Sheets (planillas de entrada y salida).
- **Variables de entorno**: `.env` con `SUPABASE_DB_URL`.

### 1.2 Arquitectura por Capas

| Capa | Componente | Responsabilidad |
|------|-----------|-----------------|
| Presentación | Streamlit `app.py` | 6 pantallas: Acceso, Inicio, Formulario, Consulta, Carga planilla, Descarga reporte. |
| Lógica de Negocio | Python (validaciones, transiciones, cálculo de saldo) | Reglas de negocio, cálculo de saldos, validación de reagendamientos. |
| Persistencia | Supabase / PostgreSQL | 8 tablas, RLS, restricciones de integridad, índices únicos. |
| Integración | WhatsApp, Email (opcional) | Enlaces dinámicos, recordatorios, encuesta. |
| Exportación | Planillas Excel | Entrada (importación histórica) y Salida (reporte mensual). |

### 1.3 Entidades de la Base de Datos (8 tablas)

1. **usuarios** - Autenticación y roles RLS (dueno, tatuador).
2. **clientes** - Ficha del cliente y segmentación.
3. **tatuajes** - Especificación técnica del diseño.
4. **motivos** - Catálogo de cancelaciones y reprogramaciones.
5. **cotizaciones** - Registro comercial y presupuesto (tabla de hechos).
6. **citas** - Reserva de bloques horarios y reagendamientos.
7. **pagos** - Movimientos independientes de dinero (tabla de hechos).
8. **reactivaciones** - Embudo comercial y seguimiento (WhatsApp).

### 1.4 Restricciones Obligatorias (Reglas de Negocio Inamovibles)

1. **Agenda por tatuador**: cada cita pertenece a un tatuador específico.
2. **Días laborables**: lunes a domingo.
3. **Bloques horarios fijos**: 10:00, 13:00, 16:00 y 18:00.
4. **Simultaneidad**: Juan Pablo y la tatuadora pueden trabajar simultáneamente (misma fecha y hora, distinto tatuador).
5. **Restricción única de agenda**: `fecha_cita + hora_bloque + id_tatuador` no puede repetirse para citas activas.
6. **Abono mínimo**: $20.000 CLP para confirmar una cita.
7. **Un reagendamiento por abono**: cada abono de $20.000 cubre exactamente un reagendamiento.

---

## 2. Módulos Funcionales

### 2.1 Módulo de Autenticación y Usuarios (Pantalla 1: Acceso)
- Login con Supabase Auth.
- Dos roles: `dueno` y `tatuador`.
- Campo `activo` (booleano), solo el dueño puede desactivar cuentas.
- `id_usuario`, `nombre`, `correo` (único), `rol`, `created_at`.

### 2.2 Módulo de Clientes (Pantalla 3: Formulario / Pantalla 4: Consulta)
- Registro obligatorio: nombre, apellido, teléfono, correo.
- Datos complementarios opcionales: sexo, edad, ciudad, Instagram, medio de contacto.
- Validación: teléfono único, formato 8-15 dígitos con `+` opcional; correo con `@`; edad 14-100.
- Edición de datos sin alterar historial financiero.
- Teléfono y correo enmascarados en listados para tatuadora.

### 2.3 Módulo de Tatuajes y Cotizaciones (Pantalla 3: Formulario)
- Registro de tatuaje: estilo (lista cerrada), categoría, zona del cuerpo (lista cerrada), tamaño (lista cerrada).
- Registro de cotización: monto cotizado (entero > 0), estado_caja, observaciones, resultado encuesta (1-5).
- Transiciones de estado según tabla 1.4.
- Una cotización puede existir sin cita asociada (prospecto).

### 2.4 Módulo de Pagos (Pantalla 3: Formulario)
- Pagos independientes: `tipo_pago` = 'Abono', 'Saldo', 'Nuevo Abono'.
- Abono mínimo $20.000 para confirmar cita.
- Cálculo: `saldo_pendiente = monto_cotizado - total_pagos_validos`.
- Pagos anulados/rechazados no reducen el saldo.

### 2.5 Módulo de Agenda y Citas (Pantalla 4: Consultas y Seguimiento)
- Agendar cita asociada a cotización y bloque disponible.
- Bloques: 10:00, 13:00, 16:00, 18:00 (lunes a domingo).
- Restricción única: `fecha_cita + hora_bloque + id_tatuador`.
- Estados: Agendada, Reagendada, Cancelada, Atendida.
- Al consultar cotizaciones o agenda después de la fecha y bloque, las citas activas no canceladas se marcan como Atendida.
- Una cotización puede tener varias sesiones; cada cita nueva mantiene el mismo `id_cotizacion` y conserva los pagos asociados.
- Una sesión nueva después de una cita atendida no consume ni exige otro abono inicial; reagendar una cita existente sigue las reglas de reagendamiento.
- `id_motivo` obligatorio si estado es Cancelada o Reagendada.
- Reagendamiento: máximo uno por abono pagado.

### 2.6 Módulo de Reactivaciones y WhatsApp (Pantalla 4: Consultas y Seguimiento)
- Enlaces dinámicos `wa.me` para reactivar cotizaciones (Solo cotizando o Abono pendiente > 3 días sin abono).
- Recordatorio día previo a la cita (único reenvío).
- Encuesta de satisfacción post-sesión.
- Confirmación manual del envío (abrir WhatsApp no confirma envío).
- `id_motivo_cierre` opcional si se cancela desde el aviso.

### 2.7 Módulo de Dashboard y Reportes (Pantalla 2: Inicio / Pantalla 6: Descarga)
- KPIs: total cotizado, pagos recibidos, cuentas por cobrar, tasa de reserva, tasa de reactivación, importes por estilo.
- Acceso: dueño ve métricas globales; tatuadora ve solo sus registros.
- Descarga de reporte mensual (Excel): solo dueño.

### 2.8 Módulo de Carga de Planilla (Pantalla 5)
- Importación masiva desde Excel (.xlsx).
- Validación fila por fila antes de insertar.
- Columnas del sistema bloqueadas (id_*, created_at, fecha_pago, fecha_generacion).
- Transacción por lote: solo filas válidas se insertan.

### 2.9 Módulo de Permisos RLS (Supabase)
- **Dueño**: administra todo, ve todos los registros, descarga reportes.
- **Tatuador**: registra sus propios clientes, cotizaciones, citas; consulta y modifica solo donde `id_tatuador = auth.uid()`; no descarga reportes.
- `id_usuario_creador`, `id_tatuador`, `id_usuario_registra` asignados por el sistema.

---

## 3. Relaciones de Base de Datos

### 3.1 Diagrama de Entidades y Relaciones (resumido)

```
usuarios (1) ----< (N) clientes        (id_usuario_creador FK)
usuarios (1) ----< (N) cotizaciones   (id_tatuador FK)
usuarios (1) ----< (N) pagos           (id_usuario_registra FK)
usuarios (1) ----< (N) reactivaciones (id_usuario_confirma FK)

clientes (1) ----< (N) cotizaciones   (id_cliente FK)

tatuajes (1) ----< (N) cotizaciones   (id_tatuaje FK)

cotizaciones (1) ----< (N) citas      (id_cotizacion FK)
cotizaciones (1) ----< (N) pagos      (id_cotizacion FK)
cotizaciones (1) ----< (N) reactivaciones (id_cotizacion FK)

citas (1) ---- (0..1) motivos         (id_motivo FK)

motivos (1) ----< (N) citas           (id_motivo FK)
motivos (1) ----< (N) reactivaciones  (id_motivo_cierre FK)
```

### 3.2 Restricciones de Integridad Definidas

| Tabla | Restricción | Tipo |
|-------|------------|------|
| usuarios | rol IN ('dueno', 'tatuador') | CHECK |
| usuarios | correo UNIQUE | UNIQUE |
| clientes | telefono UNIQUE, CHECK formato | UNIQUE + CHECK |
| clientes | edad BETWEEN 14 AND 100 (o NULL) | CHECK |
| tatuajes | estilo IN (lista cerrada) | CHECK |
| tatuajes | zona_cuerpo IN (lista cerrada) | CHECK |
| tatuajes | tamano IN (lista cerrada) | CHECK |
| cotizaciones | monto_cotizado > 0 | CHECK |
| cotizaciones | estado_caja IN (5 estados) | CHECK |
| citas | hora_bloque IN (10:00, 13:00, 16:00, 18:00) | CHECK |
| citas | fecha_cita: lunes a domingo (ISODOW 1-7) | CHECK |
| citas | estado_cita IN (4 estados) | CHECK |
| pagos | monto > 0 | CHECK |
| pagos | tipo_pago IN ('Abono','Saldo','Nuevo Abono') | CHECK |
| pagos | tipo_pago IN ('Abono','Nuevo Abono') → monto >= 20000 | CHECK |
| reactivaciones | tipo_mensaje IN (3 tipos) | CHECK |
| reactivaciones | resultado_encuesta BETWEEN 1 AND 5 (o NULL) | CHECK |

### 3.3 Índice Único de Agenda (Crítico)

**Índice único parcial sobre `(fecha_cita, hora_bloque, id_tatuador)`** para citas activas (estado_cita IN ('Agendada', 'Reagendada')). Esto impide que un mismo tatuador tenga dos citas activas en el mismo bloque y fecha.

---

## 4. Reglas de Negocio

### 4.1 Estados de Cotización (estado_caja) y Transiciones Permitidas (Tabla 1.4)

| Desde | Hacia (permitido) |
|-------|-------------------|
| Solo cotizando | Abono pendiente, Cancelado |
| Abono pendiente | Abonado/confirmado, Cancelado |
| Abonado/confirmado | Finalizado, Cancelado |
| Finalizado | (ninguno, estado final) |
| Cancelado | (ninguno; solo Dueño reabre creando nueva cotización) |

### 4.2 Estados de Cita (estado_cita)

Valores: `Agendada`, `Reagendada`, `Cancelada`, `Atendida`.

Las citas `Agendada` o `Reagendada` pasan a `Atendida` cuando ya pasó su fecha y hora de bloque, al consultar la cotización o la agenda. Una cancelación registrada antes de ese momento mantiene la cita como `Cancelada`.

### 4.3 Reglas de Pago y Abono

1. Abono mínimo para confirmar cita: **$20.000 CLP**.
2. Cada abono cubre **un solo reagendamiento**.
3. Si el cliente no asiste a la sesión ya reagendada, se exige un **nuevo abono de $20.000**.
4. `saldo_pendiente = monto_cotizado - total_pagos_validos` (pagos anulados/rechazados no cuentan).
5. `tipo_pago` = 'Abono' o 'Nuevo Abono' requiere `monto >= 20000`.
6. Las sesiones adicionales del mismo tatuaje se agregan a la cotización existente y conservan sus pagos; no consumen ni exigen otro abono mínimo.

### 4.4 Reglas de Reagendamiento

1. Máximo un reagendamiento por abono pagado.
2. Para reagendar nuevamente, se requiere un nuevo abono de $20.000.
3. `id_motivo` obligatorio cuando la cita pasa a 'Cancelada' o 'Reagendada'.

### 4.5 Reglas de Reactivación (WhatsApp)

1. Cotizaciones que requieren seguimiento: estado `Solo cotizando` o `Abono pendiente` con más de 3 días sin abono.
2. Enlaces dinámicos `wa.me` con mensaje pre-redactado.
3. Recordatorio día previo a la cita (único reenvío).
4. Confirmación manual del envío requerida (abrir enlace ≠ confirmar envío).
5. Desde un recordatorio de reactivación se puede cerrar la cotización registrando motivo de cierre.

### 4.6 Reglas de Acceso por Rol (RLS)

| Recurso | Dueño | Tatuadora |
|---------|-------|-----------|
| Métricas globales (KPIs) | Sí | No |
| Todos los registros | Sí | No |
| Sus propios registros (`id_tatuador = auth.uid()`) | Sí | Sí |
| Descargar reportes | Sí | No |
| Desactivar cuentas | Sí | No |
| Cargar planillas (todas) | Sí | Solo las suyas |
| Telefonos/correos enmascarados en listados | No | Sí |

---

## 5. Flujo de Trabajo por Rol

### 5.1 Flujo del Dueño (Juan Pablo)

```
1. Login (Acceso) → rol = 'dueno'
2. Dashboard (Inicio) → ve KPIs globales: total cotizado, pagos recibidos, cuentas por cobrar, tasas, importes por estilo
3. Registrar cliente (Formulario) → nombre, apellido, teléfono, correo (obligatorios)
4. Registrar tatuaje (Formulario) → estilo, categoría, zona, tamaño
5. Crear cotización (Formulario) → monto cotizado, estado = 'Solo cotizando'
6. Recibir abono (Formulario) → pago ≥ $20.000, estado → 'Abono pendiente'
7. Agendar cita (Consulta) → asociar cotización + bloque (10/13/16/18) + fecha (Lun-Dom)
   → estado_caja → 'Abonado/confirmado'
8. Gestionar reagendamientos → validar un reagendamiento por abono
9. Enviar recordatorios (Consulta) → WhatsApp día previo, confirmar envío manualmente
10. Cerrar cotización (Consulta) → estado → 'Finalizado' o 'Cancelado'
11. Cargar planilla (Pantalla 5) → importar histórico masivo
12. Descargar reporte mensual (Pantalla 6) → Excel con KPIs
13. Administrar usuarios → activar/desactivar cuentas de tatuadora
```

### 5.2 Flujo de la Tatuadora

```
1. Login (Acceso) → rol = 'tatuador'
2. Inicio (Inicio) → ve solo su agenda y sus cotizaciones (RLS: id_tatuador = auth.uid())
3. Registrar cliente (Formulario) → sus propios clientes
4. Registrar tatuaje y cotización (Formulario) → sus propios registros
5. Recibir abono (Formulario) → pago ≥ $20.000
6. Agendar cita (Consulta) → sus propios bloques, restricción única (fecha + hora + id_tatuador)
7. Trabajar simultáneamente con Juan Pablo → misma fecha y hora, distinto tatuador
8. Enviar recordatorios (Consulta) → WhatsApp, confirmar envío manualmente
9. Cargar planilla (Pantalla 5) → solo filas con su nombre
10. NO puede: ver KPIs globales, descargar reportes, ver registros de otro tatuador, desactivar cuentas
```

### 5.3 Flujo del Sistema (Lógica Automática)

```
- Validar teléfono único y formato antes de guardar
- Validar correo con @
- Validar edad 14-100 o NULL
- Validar estado_caja transiciones (tabla 1.4)
- Calcular saldo_pendiente después de cada pago
- Validar abono mínimo $20.000 para tipo_pago 'Abono' o 'Nuevo Abono'
- Validar índice único (fecha_cita, hora_bloque, id_tatuador) para citas activas
- Validar reagendamientos ≤ abonos pagados
- Identificar cotizaciones estancadas (> 3 días sin abono) para seguimiento
- Aplicar políticas RLS en Supabase por rol
```

---

## 6. Riesgos e Inconsistencias Detectadas

### 6.1 Riesgos Técnicos

| # | Riesgo | Descripción | Impacto | Mitigación |
|---|--------|-------------|---------|------------|
| R1 | **Índice único parcial no implementado en schema.sql** | El schema.sql no incluye el índice único parcial sobre `(fecha_cita, hora_bloque, id_tatuador)` para citas activas. Solo tiene CHECK en `hora_bloque`. | Alto - permite doble agendamiento del mismo tatuador en mismo bloque | Agregar índice parcial o trigger de validación en Supabase |
| R2 | **Falta de trigger para transiciones de estado_caja** | El schema no incluye trigger que valide transiciones según tabla 1.4. Solo CHECK de valores permitidos. | Medio - permite transiciones inválidas desde DB | Implementar trigger o función PL/pgSQL |
| R3 | **Falta de función/trigger para reagendamientos por abono** | No hay mecanismo automático que cuente abonos pagados vs. reagendamientos. | Medio - permite reagendamientos ilimitados sin abono adicional | Función PL/pgSQL o validación en capa de aplicación |
| R4 | **Correo en clientes permite cadena vacía** | `correo DEFAULT ''` con CHECK que permite `''` (no válido con `@`). | Bajo - datos inconsistentes | Cambiar DEFAULT a NULL o forzar NOT NULL con formato válido |
| R5 | **sexo, ciudad, medio_contacto tienen DEFAULT en schema** | DEFAULT valores que no están en la lista cerrada del diccionario (ej. 'Coquimbo / La Serena' vs lista 'Coquimbo','La Serena'). | Bajo - valores por defecto inválidos | Alinear DEFAULT con valores de lista cerrada |
| R6 | **resultado_encuesta es VARCHAR en schema, debería ser INTEGER** | Diccionario dice Entero (1-5), schema define `character varying DEFAULT 'Sin encuesta'`. | Medio - tipo de dato incorrecto | Cambiar a INTEGER con CHECK 1-5 |
| R7 | **RLS no definido en schema.sql** | No hay políticas `CREATE POLICY` en el schema. Solo se menciona en requerimientos. | Alto - sin aislamiento de datos por rol | Agregar políticas RLS para usuarios, clientes, cotizaciones, citas, pagos, reactivaciones |
| R8 | **Supabase Auth no vinculada con tabla usuarios** | Tabla `usuarios` tiene `id_usuario` UUID pero no hay relación explícita con `auth.users` de Supabase. | Medio - desincronización posible | Usar `id_usuario` como referencia a `auth.users.id` o sincronizar vía trigger |

### 6.2 Inconsistencias Entre Fuentes

| # | Fuente A | Fuente B | Inconsistencia | Criterio de Resolución |
|---|----------|----------|----------------|----------------------|
| I1 | Mockups (Figma) | Requerimientos | Mockups pueden mostrar validaciones diferentes o campos adicionales | **Requerimientos actualizados prevalecen** (regla obligatoria del usuario) |
| I2 | Resumen ejecutivo | Requerimientos | Resumen menciona "lunes a viernes" en planilla de entrada (p.309) | **Lunes a domingo** (bloque obligatorio según reglas) |
| I3 | schema.sql | Diccionario | `resultado_encuesta` VARCHAR vs Entero | **Diccionario** (Entero 1-5) |
| I4 | schema.sql | Diccionario | `correo` DEFAULT '' en clientes | **Diccionario** (obligatorio, formato válido) |
| I5 | schema.sql | Requerimientos | Falta índice único de agenda en schema | **Requerimientos** (RF18, restricción obligatoria) |

### 6.3 Riesgos de Negocio

| # | Riesgo | Descripción | Impacto |
|---|--------|-------------|---------|
| B1 | **Dependencia de confirmación manual de WhatsApp** | El envío no se confirma automáticamente al abrir el enlace. Si el usuario olvida confirmar, el registro queda sin `fecha_confirmado_envio`. | Medio - seguimiento incompleto |
| B2 | **Un solo reagendamiento por abono** | Si cliente no asiste a la sesión reagendada, requiere nuevo abono $20.000. Puede generar fricción con clientes. | Medio - experiencia de cliente |
| B3 | **Abono mínimo $20.000 como barrera** | Citas de bajo valor pueden no justificar el abono mínimo. | Bajo - pérdida de cotizaciones pequeñas |
| B4 | **Home studio sin horario fijo** | Bloques rígidos (10, 13, 16, 18) pueden no adaptarse a cambios de disponibilidad del tatuador. | Bajo - rigidez operativa |

### 6.4 Brechas entre Mockups y Requerimientos (Nota)

Los archivos PDF de mockups no pudieron leerse directamente en este análisis. Según el Resumen Ejecutivo, los mockups contienen 6 secciones (Acceso, Inicio, Cotización y Registro, Consultas y Seguimiento, Carga de planilla, Descarga de reporte) con estados de vacío/error/exito y anotaciones de validación numeradas. **Si los mockups contradicen los requerimientos actualizados, los requerimientos prevalecen** según la regla obligatoria establecida.

---

## 7. Decisiones de Diseño Pendientes (Para Implementación)

1. Implementar índice único parcial `(fecha_cita, hora_bloque, id_tatuador)` en Supabase.
2. Crear trigger de validación de transiciones `estado_caja`.
3. Crear función para contar reagendamientos vs. abonos pagados.
4. Definir políticas RLS explícitas para cada tabla.
5. Sincronizar tabla `usuarios` con Supabase Auth.
6. Corregir tipos de dato (`resultado_encuesta` → INTEGER, `correo` → NOT NULL válido).
7. Corregir valores DEFAULT para alinear con listas cerradas del diccionario.