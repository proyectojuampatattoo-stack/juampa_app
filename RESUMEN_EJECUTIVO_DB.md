# Resumen Ejecutivo - schema.sql

## 1. Tablas creadas (8)

| Tabla | Descripción |
|-------|-------------|
| usuarios | Autenticación y roles (dueno, tatuador) |
| clientes | Ficha del cliente y segmentación |
| tatuajes | Especificación técnica del diseño |
| motivos | Catálogo de cancelaciones y reprogramaciones |
| cotizaciones | Registro comercial y presupuesto (hechos) |
| citas | Reserva de bloques horarios y reagendamientos |
| pagos | Movimientos independientes de dinero (hechos) |
| reactivaciones | Embudo comercial y seguimiento (WhatsApp) |

## 2. Constraints principales

- **usuarios**: rol IN ('dueno','tatuador'), correo UNIQUE, nombre 1-50 chars
- **clientes**: telefono UNIQUE + formato ^\+?[0-9]{8,15}$, correo con @, edad 14-100 o NULL, sexo/ciudad/medio_contacto lista cerrada
- **tatuajes**: estilo, zona_cuerpo, tamano lista cerrada
- **motivos**: descripcion lista cerrada (5 valores)
- **cotizaciones**: monto_cotizado > 0, estado_caja 5 estados, observaciones ≤ 500 chars, resultado_encuesta 1-5 o NULL
- **citas**: hora_bloque IN (10:00,13:00,16:00,18:00), ISODOW 1-7 (lunes-domingo), estado_cita 4 estados, id_motivo requerido si Cancelada/Reagendada; `id_cotizacion` mantiene relación uno-a-muchos, sin UNIQUE
- **pagos**: monto > 0, tipo_pago IN (Abono,Saldo,Nuevo Abono), Abono/Nuevo Abono ≥ $20.000

## 3. Índices

- `citas_pkey`: clave primaria de las citas
- `idx_citas_agenda_unica_activa`: única regla de integridad de agenda; UNIQUE parcial (fecha_cita, hora_bloque, id_tatuador) WHERE estado_cita IN ('Agendada','Reagendada')
- `idx_citas_fecha_bloque`: índice no único de rendimiento (fecha_cita, hora_bloque)
- `idx_citas_fecha` y `idx_citas_tatuador`: índices no únicos para filtros por fecha y por tatuador/RLS
- `idx_cotizaciones_estado_caja`, `idx_cotizaciones_tatuador`, `idx_cotizaciones_cliente`
- `idx_pagos_cotizacion`, `idx_pagos_fecha`
- `idx_reactivaciones_cotizacion`
- `idx_clientes_telefono`, `idx_usuarios_rol`

## 4. Triggers (2)

| Trigger | Tabla | Evento | Función |
|---------|-------|--------|---------|
| trg_validar_transicion_estado_caja | cotizaciones | BEFORE UPDATE estado_caja | fn_validar_transicion_estado_caja |
| trg_validar_reagendamiento_disponible | citas | BEFORE INSERT/UPDATE | fn_validar_reagendamiento_disponible |

## 5. Funciones (4)

| Función | Propósito |
|---------|-----------|
| fn_validar_transicion_estado_caja() | Valida transiciones según tabla 1.4 (Solo cotizando→Abono pendiente/Cancelado, etc.) |
| fn_validar_reagendamiento_disponible() | Valida máximo 1 reagendamiento por abono de $20.000 |
| fn_calcular_saldo_pendiente(uuid) | Retorna monto_cotizado - SUM(pagos) de una cotización |
| fn_bloque_disponible(date, time, uuid, uuid?) | Verifica si un bloque horario está libre para un tatuador |

## 6. Vistas para reportes (7)

| Vista | Propósito |
|-------|-----------|
| vw_reporte_cotizaciones | Reporte mensual completo con cliente, tatuaje, tatuador, pagos, saldo, citas |
| vw_dashboard_kpis | KPIs: total cotizado, pagado, cuentas por cobrar, tasa reserva, tasa reactivación |
| vw_importes_por_estilo | Agrupación por estilo de tatuaje |
| vw_agenda_tatuador | Citas con datos de cliente, tatuador, motivo, monto |
| vw_cotizaciones_seguimiento | Cotizaciones estancadas > 3 días sin abono |
| vw_historial_pagos | Historial de pagos con saldo después de cada pago |

## 7. Políticas RLS

| Rol | Alcance |
|-----|---------|
| dueno | Acceso total a todas las tablas |
| tatuador | Solo registros donde id_tatuador = auth.uid() (citas, cotizaciones, pagos, reactivaciones) o id_usuario_creador = auth.uid() (clientes) |
| Ambos | Lectura de motivos |

**Regla agenda**: índice único parcial permite citas simultáneas para tatuadores distintos en misma fecha y hora; bloquea doble agendamiento del mismo tatuador.