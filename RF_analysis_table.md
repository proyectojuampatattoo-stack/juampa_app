# Tabla de Comparación RF1-RF28 vs Código Actual

| RF | Requerimiento | Estado | Archivo(s) | Qué falta |
|----|--------------|--------|------------|----------|
| **RF1** | Registrar datos obligatorios cliente (nombre, teléfono/WhatsApp, correo) | **Completo** | `backend/app/services/clientes.py`, `frontend/streamlit/vistas/clientes.py`, `frontend/streamlit/vistas/formulario.py` | |
| **RF2** | Datos complementarios cliente (sexo, edad, ciudad, Instagram, medio contacto) | **Completo** | `backend/app/services/clientes.py`, `frontend/streamlit/vistas/clientes.py` | |
| **RF3** | Datos tatuaje para cotizar (estilo, categoría, zona cuerpo, tamaño) | **Completo** | `backend/app/services/tatuajes.py`, `backend/app/services/cotizaciones.py`, `frontend/streamlit/vistas/cotizacion.py` | |
| **RF4** | Registrar monto cotizado y cada pago como movimiento independiente | **Completo** | `backend/app/services/cotizaciones.py`, `backend/app/services/pagos.py`, `frontend/streamlit/vistas/cotizacion.py` | |
| **RF5** | Crear cotización sin reservar horario; asociar cita + bloque disponible; abono $20.000 confirma | **Completo** | `backend/app/services/cotizaciones.py`, `backend/app/services/agenda.py`, `frontend/streamlit/vistas/cotizacion.py` | |
| **RF6** | Revisar y confirmar manualmente envío de recordatorios; desde reactivación cerrar cotización con motivo | **Completo** | `backend/app/services/reactivaciones.py`, `frontend/streamlit/vistas/seguimiento.py` | La lógica `confirmar_envio()` existe en backend y UI Streamlit con `on_change` en agenda; el motivo de cierre se registra al cerrar tarea |
| **RF7** | Actualizar datos del cliente sin alterar historial pagos/citas/cotizaciones pasadas | **Completo** | `backend/app/services/clientes.py`, `frontend/streamlit/vistas/clientes.py` | |
| **RF8** | Datos opcionales no impiden crear cotización ni cita; completar después | **Completo** | `backend/app/services/cotizaciones.py`, `frontend/streamlit/vistas/cotizacion.py`, `frontend/streamlit/vistas/clientes.py` | |
| **RF9** | Consultar dashboard, agenda y disponibilidad bloques horarios | **Completo** | `backend/app/services/dashboard.py`, `backend/app/services/agenda.py`, `frontend/streamlit/vistas/dashboard.py`, `frontend/streamlit/vistas/agenda.py` | |
| **RF10** | Cambiar estado cotización entre estados permitidos con validación de transición (tabla 1.4) | **Completo** | `backend/app/services/cotizaciones.py`, `frontend/streamlit/vistas/cotizacion.py` | |
| **RF11** | Registrar observaciones tatuaje y resultado encuesta satisfacción (puntaje y comentario) | **Completo** | `backend/app/services/cotizaciones.py`, `frontend/streamlit/vistas/cotizacion.py`, `frontend/streamlit/vistas/cotizacion_detalle.py` | `resultado_encuesta` (1-5) ya está en la BD y se guarda al finalizar cotización; el campo se ve en la ficha de detalle |
| **RF12** | Cancelar cita por imprevistos, registrar motivo obligatorio; cancelar cita no cancela automáticamente cotización | **Completo** | `backend/app/services/citas.py`, `frontend/streamlit/vistas/agenda.py` | |
| **RF13** | Dueño puede hacer funciones dueño y tatuador desde misma cuenta; no requiere dos cuentas | **Completo** | `frontend/streamlit/vistas/inicio.py`, `backend/app/services/dashboard.py` | |
| **RF14** | Cobrar nuevo abono $20.000 para reagendar; si no asistió, nuevo abono $20.000 | **Completo** | `backend/app/services/cotizaciones.py`, `backend/app/services/agenda.py`, `frontend/streamlit/vistas/agenda.py` | |
| **RF15** | Validar campos obligatorios, formato teléfono (solo números, "+" opcial, 8-15 dígitos), formato correo (@), duplicidad teléfono | **Completo** | `backend/app/services/clientes.py`, `backend/app/core/security.py` | |
| **RF16** | Sistema calcula total pagos válidos y saldo pendiente: saldo_pendiente = monto_cotizado - total_pagos_validos | **Completo** | `backend/app/services/dashboard.py`, `frontend/streamlit/vistas/dashboard.py` | |
| **RF17** | Exige abono mínimo $20.000 para confirmar cita; solo nuevo abono si no se presentó a sesión reagendada | **Completo** | `backend/app/services/agenda.py`, `frontend/streamlit/vistas/agenda.py` | |
| **RF18** | Impide mismo tatuador tener dos citas activas en mismo bloque y fecha (lunes a domingo, bloques 10:00, 13:00, 16:00, 18:00); permite citas simultáneas si tatuadores distintos | **Completo** | `backend/app/services/agenda.py`, `frontend/streamlit/vistas/agenda.py` | |
| **RF19** | Permite guardar cotización sin cita asociada; no crear registro en cita y agenda no se bloquea | **Completo** | `backend/app/services/cotizaciones.py`, `frontend/streamlit/vistas/cotizacion.py` | |
| **RF20** | Identificar y listar cotizaciones que requieren seguimiento (Solo cotizando o Abono pendiente con >3 días sin abono) | **Completo** | `backend/app/services/dashboard.py`, `frontend/streamlit/vistas/dashboard.py` | |
| **RF21** | Generar dashboard con total cotizado, pagos recibidos, cuentas por cobrar, tasa reserva, tasa reactivación, importes por estilo | **Completo** | `backend/app/services/dashboard.py`, `frontend/streamlit/vistas/dashboard.py` | |
| **RF22** | Conservar historial clientes/citas/pagos/citas/reagendamientos/recordatorios; editar datos actuales no borra operaciones históricas | **Completo** | En todo el backend (SQL no usa soft-delete; lógicas de UPDATE/DELETE filtradas por RLS/fechas) | |
| **RF23** | Aplicar permisos diferenciados con políticas RLS en Supabase: dueño administra todo; tatuador registra propios clientes/citas/cota y carga planillas, solo consulta y modifica registros donde id_tatuador = auth.uid(), y no puede descargar reportes | **Completo** | `backend/app/core/config.py`, `backend/app/services/usuarios.py`, `frontend/streamlit/utils/session.py`, `frontend/streamlit/vistas/` | |
| **RF25** | Limitar reagendamientos a cantidad de abonos pagados; aviso: "Este abono ya cubrió un reagendamiento. Se requiere un nuevo abono de $20.000" | **Completo** | `backend/app/services/agenda.py`, `frontend/streamlit/vistas/agenda.py` | |
| **RF26** | Generar enlace dinámico WhatsApp con mensaje pre-redactado, dirigido al número del cliente, para reactivar cotizaciones en estado Solo cotizando o Abono pendiente | **Completo** | `backend/app/services/reactivaciones.py`, `frontend/streamlit/vistas/seguimiento.py` | `whatsapp_link()` genera el enlace `wa.me/...`; está conectado en el panel de reactivaciones |
| **RF27** | WhatsApp para recordatorio día previo a cita (único reenvío) y seguimiento posterior a sesión | **Completo** | `backend/app/services/reactivaciones.py`, `frontend/streamlit/vistas/seguimiento.py` | Los mensajes de recordatorio y seguimiento se generan y envían vía WhatsApp desde el panel de seguimiento |
| **RF28** | WhatsApp sirve de canal para enviar enlace a encuesta de satisfacción | **Falta** | No hay flujo UI dedicado en Streamlit para "Enviar encuesta satisfacción por WhatsApp" como operación standalone | El backend tiene la infraestructura: reactivaciones con `tipo_mensaje = 'Encuesta Satisfaccion'`, `dashboard.py` trae `encuestas_pendientes`, y `resultado_encuesta` (1-5) se guarda en `cotizaciones`. Pero no hay una página/vista de Streamlit dedicada específicamente a "enviar la encuesta de satisfacción por WhatsApp" como operación distinta a la reactivación general. El guardado del resultado ocurre al `finalizar_cotizacion()`, no mediante un flujo WhatsApp independiente. |

## Resumen de hallazgos críticos

### Página de encuesta de satisfacción con enlace por WhatsApp que guarda resultado_encuesta
- **Estado: FALTA** (RF28)
- Hallazgos:
  - ✅ Backend: `resultado_encuesta` existe en `public.cotizaciones` (entero 1-5, nullable)
  - ✅ Backend: `finalizar_cotizacion()` guarda el resultado al finalizar cotización
  - ✅ Backend: `reactivaciones.py` crea reactivaciones con `tipo_mensaje = 'Encuesta Satisfaccion'`
  - ✅ Backend: `dashboard.py` trae `encuestas_pendientes` filtrando por ese tipo de mensaje
  - ❌ Frontend/Streamlit: **No hay página/vista dedicada** para enviar el enlace de la encuesta de satisfacción específicamente por WhatsApp como operación standalone
  - ❌ Frontend/Streamlit: El flujo de guardar `resultado_encuesta` ocurre al `finalizar_cotizacion()` (al marcar cita como Atendida + Finalizado), **no** mediante un flujo WhatsApp independiente
  - ❌ Frontend/Streamlit: No hay botón "Enviar encuesta por WhatsApp" que lleve a un formulario y guarde el resultado en la cotización

### Lista de reactivaciones con confirmación manual de envío
- **Estado: Completo** (RF6), con salvedad
- Hallazgos:
  - ✅ Backend: `reactivaciones_svc.confirmar_envio(db, id_reactivacion, user)` en `backend/app/services/reactivaciones.py:99-119` actualiza `fecha_confirmado_envio = CURRENT_TIMESTAMP` y `id_usuario_confirma`
  - ✅ Frontend: `seguimiento.py:70-77` tiene la función `confirmar_envio()` conectada vía `on_change` en el agenda (`agenda.py:196,219`)
  - ✅ Frontend: El panel de seguimiento muestra reactivaciones pendientes y permite confirmar el envío
  - ⚠️ Nota: La confirmación está atada al flujo de "Cerrar tarea" en la agenda; si se accede por otros entry points, la UI puede variar, pero la lógica subyacente de confirmación manual existe y funciona

### Cambios vigentes considerados
- **Lunes a domingo, agenda única por fecha+bloque+tatuador**: Implementado en `backend/app/services/agenda.py` con `_mapas_ocupacion()` que bloquea por `id_tatuador, fecha_cita, hora_bloque`; la agenda permite citas simultáneas si pertenecen a tatuadores distintos
- **Cita asumida concretada si no se cancela**: La lógica de negocio asume que una cita agendada se mantiene en estado 'Agendada' hasta que el usuario (tatuador o dueño) cambia su estado a 'Cancelada' o 'Atendida'; no hay auto-cancelación por vencimiento de tiempo, el seguimiento RF20 identifica las que llevan >3 días sin abono