# BACKEND_DESIGN.md - Juampa Tattoo (FastAPI)

## 1. Estructura de Carpetas

```
app/
├── __init__.py
├── main.py                      # FastAPI app, lifespan, routers inclusion
├── api/
│   ├── __init__.py
│   ├── deps.py                  # get_db, get_current_user
│   └── v1/
│       ├── __init__.py
│       ├── api.py               # Router principal v1
│       ├── endpoints/
│       │   ├── __init__.py
│       │   ├── usuarios.py
│       │   ├── clientes.py
│       │   ├── tatuajes.py
│       │   ├── cotizaciones.py
│       │   ├── citas.py
│       │   ├── pagos.py
│       │   ├── reactivaciones.py
│       │   ├── dashboard.py
│       │   └── reportes.py
│       └── dependencies.py
├── core/
│   ├── __init__.py
│   ├── config.py                # Settings (Supabase URL, JWT secret)
│   ├── security.py              # JWT create/verify, password hash
│   └── database.py              # Supabase client, session
├── models/
│   ├── __init__.py
│   ├── domain.py                # Pydantic domain models (optional)
│   └── schemas.py               # SQLAlchemy/ORM models if used
├── schemas/
│   ├── __init__.py
│   ├── usuarios.py
│   ├── clientes.py
│   ├── tatuajes.py
│   ├── citas.py
│   ├── cotizaciones.py
│   ├── pagos.py
│   ├── reactivaciones.py
│   ├── dashboard.py
│   └── reportes.py
├── services/
│   ├── __init__.py
│   ├── usuarios.py
│   ├── clientes.py
│   ├── tatuajes.py
│   ├── cotizaciones.py
│   ├── citas.py                 # Validación agenda, disponibilidad bloques
│   ├── pagos.py                 # Cálculo saldo, validación abono mínimo
│   ├── reactivaciones.py        # Enlaces WhatsApp, recordatorios
│   ├── dashboard.py             # KPIs, métricas
│   └── reportes.py              # Generación datos reporte mensual
├── auth/
│   ├── __init__.py
│   ├── dependencies.py          # get_current_user, require_dueno, require_tatuador
│   └── jwt.py                   # Token creation, verification
└── validators/
    ├── __init__.py
    ├── telefono.py              # Formato 8-15 dígitos, + opcional
    ├── correo.py                # Formato usuario@dominio.ext
    ├── edad.py                  # 14-100
    ├── estado_caja.py           # Transiciones tabla 1.4
    └── agenda.py                # Bloque disponible, reagendamiento por abono
```

## 2. Modelos de Dominio (Pydantic)

### 2.1 Usuarios
- `UsuarioBase`: nombre, correo, rol, activo
- `UsuarioCreate`: UsuarioBase + password
- `UsuarioUpdate`: nombre, rol, activo
- `UsuarioOut`: id_usuario, nombre, correo, rol, activo, created_at
- `Token`: access_token, token_type

### 2.2 Clientes
- `ClienteBase`: nombre, apellido, telefono, correo, instagram, sexo, edad, ciudad, medio_contacto
- `ClienteCreate`: ClienteBase
- `ClienteUpdate`: campos opcionales de ClienteBase
- `ClienteOut`: id_cliente + ClienteBase + id_usuario_creador + created_at

### 2.3 Tatuajes
- `TatuajeBase`: estilo, categoria, zona_cuerpo, tamano
- `TatuajeCreate`: TatuajeBase
- `TatuajeOut`: id_tatuaje + TatuajeBase

### 2.4 Cotizaciones
- `CotizacionBase`: id_cliente, id_tatuaje, id_tatuador, monto_cotizado, estado_caja, observaciones, resultado_encuesta
- `CotizacionCreate`: CotizacionBase
- `CotizacionUpdate`: estado_caja, observaciones, resultado_encuesta
- `CotizacionOut`: id_cotizacion + CotizacionBase + created_at, saldo_pendiente calculado

### 2.5 Citas
- `CitaBase`: id_cotizacion, fecha_cita, hora_bloque, estado_cita, id_motivo, id_tatuador
- `CitaCreate`: CitaBase
- `CitaUpdate`: estado_cita, id_motivo
- `CitaOut`: id_cita + CitaBase + created_at

### 2.6 Pagos
- `PagoBase`: id_cotizacion, monto, tipo_pago, id_usuario_registra
- `PagoCreate`: PagoBase
- `PagoOut`: id_pago + PagoBase + fecha_pago

### 2.7 Reactivaciones
- `ReactivacionBase`: id_cotizacion, tipo_mensaje, fecha_confirmado_envio, id_usuario_confirma, id_motivo_cierre
- `ReactivacionCreate`: ReactivacionBase
- `ReactivacionOut`: id_reactivacion + ReactivacionBase + fecha_generacion

### 2.8 Dashboard
- `DashboardKPIs`: total_cotizado, total_pagado, cuentas_por_cobrar, tasa_reserva, tasa_reactivacion
- `ImportePorEstilo`: estilo, total_cotizaciones, total_cotizado, total_pagado, saldo_pendiente

### 2.9 Reportes
- `ReporteMensual`: lista de cotizaciones con cliente, tatuador, montos, estado, citas

## 3. Servicios por Módulo

### 3.1 Usuarios Service
- `create_usuario(db, usuario)`: crear con rol válido
- `get_usuario(db, id_usuario)`
- `get_usuarios(db, skip, limit)`: solo dueno
- `update_usuario(db, id_usuario, datos)`: solo dueno modifica rol/activo
- `deactivate_usuario(db, id_usuario)`: solo dueno

### 3.2 Clientes Service
- `create_cliente(db, cliente, id_usuario_creador)`: validar teléfono único
- `get_clientes(db, current_user)`: filtro por RLS equivalente (id_usuario_creador o tatuador propio)
- `get_cliente(db, id_cliente)`
- `update_cliente(db, id_cliente, datos)`: sin alterar historial financiero

### 3.3 Tatuajes Service
- `create_tatuaje(db, tatuaje)`
- `get_tatuajes(db)`
- `get_tatuaje(db, id_tatuaje)`

### 3.4 Cotizaciones Service
- `create_cotizacion(db, cotizacion)`: estado inicial 'Solo cotizando'
- `get_cotizaciones(db, current_user)`: filtro por id_tatuador o dueno
- `update_estado_caja(db, id_cotizacion, nuevo_estado)`: validar transición tabla 1.4
- `calcular_saldo_pendiente(db, id_cotizacion)`: monto_cotizado - SUM(pagos)
- `get_cotizaciones_seguimiento(db)`: estado Solo cotizando o Abono pendiente > 3 días

### 3.5 Citas Service
- `crear_cita(db, cita)`: validar bloque disponible (fn_bloque_disponible equivalente)
- `get_citas(db, current_user)`: filtro por id_tatuador o dueno
- `reagendar_cita(db, id_cita, nueva_fecha, nuevo_bloque)`: validar 1 reagendamiento por abono
- `cancelar_cita(db, id_cita, id_motivo)`: id_motivo obligatorio
- `marcar_atendida(db, id_cita)`

### 3.6 Pagos Service
- `registrar_pago(db, pago)`: validar abono mínimo $20.000 si tipo_pago Abono/Nuevo Abono
- `get_pagos_por_cotizacion(db, id_cotizacion)`
- `calcular_saldo(db, id_cotizacion)`

### 3.7 Reactivaciones Service
- `generar_enlace_whatsapp(db, id_cotizacion, tipo_mensaje)`: wa.me con mensaje pre-redactado
- `confirmar_envio(db, id_reactivacion, id_usuario_confirma)`
- `cerrar_desde_reactivacion(db, id_reactivacion, id_motivo_cierre)`

### 3.8 Dashboard Service
- `obtener_kpis(db)`: consultar vista vw_dashboard_kpis
- `obtener_importes_por_estilo(db)`: consultar vista vw_importes_por_estilo

### 3.9 Reportes Service
- `generar_reporte_mensual(db, fecha_inicio, fecha_fin)`: consultar vista vw_reporte_cotizaciones
- `exportar_datos_reporte(db)`: datos para descarga Excel

## 4. Validaciones (Validators)

### 4.1 Telefono
- Formato: `^\+?[0-9]{8,15}$`
- Unicidad contra tabla clientes

### 4.2 Correo
- Formato: `^[^@\s]+@[^@\s]+\.[^@\s]+$`

### 4.3 Edad
- Entero entre 14 y 100, o NULL

### 4.4 Estado Caja (Tabla 1.4)
- Solo cotizando → Abono pendiente, Cancelado
- Abono pendiente → Abonado/confirmado, Cancelado
- Abonado/confirmado → Finalizado, Cancelado
- Finalizado → sin transición
- Cancelado → sin transición (solo dueno reabre creando nueva)

### 4.5 Agenda
- Bloques válidos: 10:00, 13:00, 16:00, 18:00
- Días: lunes a domingo (ISODOW 1-7)
- Único: fecha_cita + hora_bloque + id_tatuador para citas activas
- Reagendamiento: máximo 1 por abono de $20.000 pagado

### 4.6 Pagos
- Abono/Nuevo Abono: monto ≥ $20.000
- Saldo: monto > 0 sin mínimo

## 5. Autenticación y Autorización (Auth)

### 5.1 JWT
- Token de acceso con `id_usuario`, `rol`, `exp`
- Secreto desde variables de entorno
- Algoritmo HS256

### 5.2 Dependencias
- `get_current_user`: extraer usuario del token JWT
- `require_dueno`: solo usuarios con rol 'dueno'
- `require_tatuador`: solo usuarios con rol 'tatuador'
- `require_dueno_o_tatuador`: cualquier rol autenticado

### 5.3 Reglas de Acceso por Endpoint

| Módulo | Dueño | Tatuador |
|--------|-------|----------|
| Usuarios CRUD | Sí | No (solo propio) |
| Clientes CRUD | Sí | Solo creados por él |
| Tatuajes CRUD | Sí | Solo asociados a sus citas |
| Cotizaciones CRUD | Sí | Solo suyas (id_tatuador) |
| Citas CRUD | Sí | Solo suyas (id_tatuador) |
| Pagos CRUD | Sí | Solo de sus cotizaciones |
| Reactivaciones CRUD | Sí | Solo de sus cotizaciones |
| Dashboard KPIs | Sí | No |
| Reportes | Sí | No |

## 6. Endpoints API (Resumen)

### Usuarios
- `POST /usuarios` - Crear usuario (dueno)
- `GET /usuarios` - Listar (dueno)
- `GET /usuarios/{id}` - Obtener
- `PUT /usuarios/{id}` - Actualizar (dueno)
- `DELETE /usuarios/{id}` - Desactivar (dueno)
- `POST /auth/login` - Login
- `POST /auth/refresh` - Renovar token

### Clientes
- `POST /clientes` - Crear
- `GET /clientes` - Listar (filtrado por rol)
- `GET /clientes/{id}` - Obtener
- `PUT /clientes/{id}` - Actualizar

### Tatuajes
- `POST /tatuajes` - Crear
- `GET /tatuajes` - Listar
- `GET /tatuajes/{id}` - Obtener

### Cotizaciones
- `POST /cotizaciones` - Crear
- `GET /cotizaciones` - Listar (filtrado por rol)
- `GET /cotizaciones/{id}` - Obtener
- `PUT /cotizaciones/{id}/estado` - Cambiar estado_caja (validar transición)
- `GET /cotizaciones/{id}/saldo` - Calcular saldo pendiente
- `GET /cotizaciones/seguimiento` - Listar estancadas

### Citas
- `POST /citas` - Crear (validar bloque disponible)
- `GET /citas` - Listar (filtrado por rol)
- `GET /citas/{id}` - Obtener
- `PUT /citas/{id}/reagendar` - Reagendar (validar 1 por abono)
- `PUT /citas/{id}/cancelar` - Cancelar (id_motivo requerido)
- `PUT /citas/{id}/atender` - Marcar atendida

### Pagos
- `POST /pagos` - Registrar pago (validar abono mínimo)
- `GET /pagos/cotizacion/{id}` - Listar pagos de cotización
- `GET /pagos/saldo/{id_cotizacion}` - Obtener saldo pendiente

### Reactivaciones
- `POST /reactivaciones` - Generar enlace WhatsApp
- `GET /reactivaciones` - Listar (filtrado por rol)
- `PUT /reactivaciones/{id}/confirmar` - Confirmar envío
- `PUT /reactivaciones/{id}/cerrar` - Cerrar cotización con motivo

### Dashboard
- `GET /dashboard/kpis` - Obtener KPIs (solo dueno)
- `GET /dashboard/importes-estilo` - Importes por estilo (solo dueno)

### Reportes
- `GET /reportes/mensual` - Reporte mensual (solo dueno)
- `GET /reportes/exportar` - Datos para Excel (solo dueno)

## 7. Manejo de Errores

- `400 Bad Request`: validación de negocio fallida (transición estado, reagendamiento excedido, abono insuficiente)
- `401 Unauthorized`: token inválido o expirado
- `403 Forbidden`: rol no autorizado para el recurso
- `404 Not Found`: recurso no existe
- `409 Conflicto`: bloque de agenda no disponible, teléfono duplicado

## 8. Notas de Implementación

- Toda validación de negocio crítica (transiciones, reagendamientos, abono mínimo) se refuerza en BD con triggers y constraints del schema.sql
- El backend actúa como capa de orquestación y validación previa antes de escribir a Supabase
- RLS en Supabase actúa como segunda capa de seguridad
- Las consultas de reportes usan las vistas definidas en schema.sql para consistencia