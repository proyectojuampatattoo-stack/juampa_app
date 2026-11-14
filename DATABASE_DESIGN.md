# DATABASE_DESIGN.md - Juampa Tattoo

## 1. Estructura de Carpetas Profesional

```
juampa_app/
├── app/
│   ├── __init__.py
│   ├── main.py                      # FastAPI entry point
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py                  # Dependencias (DB, auth)
│   │   ├── clients.py
│   │   ├── tattoos.py
│   │   ├── quotes.py                # Cotizaciones
│   │   ├── appointments.py          # Citas
│   │   ├── payments.py              # Pagos
│   │   ├── reactivations.py         # Reactivaciones/WhatsApp
│   │   └── auth.py                  # Login, perfil
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py                # Variables de entorno
│   │   ├── security.py              # JWT, hash
│   │   └── database.py              # Conexión Supabase
│   ├── models/
│   │   ├── __init__.py
│   │   ├── schemas.py               # Pydantic schemas
│   │   └── domain.py                # Modelos de dominio
│   ├── services/
│   │   ├── __init__.py
│   │   ├── agenda.py                # Lógica de bloques y disponibilidad
│   │   ├── pagos.py                 # Cálculo de saldos, abonos
│   │   ├── cotizaciones.py          # Transiciones de estado
│   │   └── whatsapp.py              # Enlaces wa.me
│   └── utils/
│       ├── __init__.py
│       └── validators.py            # Teléfono, correo, edad
├── database/
│   ├── schema.sql                   # Esquema completo (este documento)
│   ├── migrations/
│   │   ├── 001_initial_schema.sql
│   │   └── 002_seed_motivos.sql
│   └── seeds/
│       └── motivos.sql              # Datos catálogo motivos
├── frontend/
│   └── streamlit/
│       ├── pages/
│       ├── components/
│       └── utils/
├── tests/
│   ├── unit/
│   └── integration/
├── .env
├── .env.example
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## 2. Modelo Entidad-Relación (Resumen)

- **usuarios** (1) —< (N) **clientes** (id_usuario_creador)
- **usuarios** (1) —< (N) **cotizaciones** (id_tatuador)
- **usuarios** (1) —< (N) **pagos** (id_usuario_registra)
- **usuarios** (1) —< (N) **reactivaciones** (id_usuario_confirma)
- **clientes** (1) —< (N) **cotizaciones** (id_cliente)
- **tatuajes** (1) —< (N) **cotizaciones** (id_tatuaje)
- **cotizaciones** (1) —< (N) **citas** (id_cotizacion)
- **cotizaciones** (1) —< (N) **pagos** (id_cotizacion)
- **cotizaciones** (1) —< (N) **reactivaciones** (id_cotizacion)
- **citas** (1) — (0..1) **motivos** (id_motivo)
- **motivos** (1) —< (N) **citas** (id_motivo)
- **motivos** (1) —< (N) **reactivaciones** (id_motivo_cierre)

## 3. Reglas de Negocio Implementadas en BD

1. **Agenda por tatuador**: índice único parcial `(fecha_cita, hora_bloque, id_tatuador)` para citas activas (`Agendada`, `Reagendada`). Permite simultaneidad entre tatuadores distintos.
2. **Bloques fijos**: `hora_bloque` CHECK en `10:00, 13:00, 16:00, 18:00`.
3. **Días laborables**: `fecha_cita` CHECK lunes a domingo (`ISODOW BETWEEN 1 AND 7`).
4. **Abono mínimo**: `tipo_pago IN ('Abono','Nuevo Abono')` requiere `monto >= 20000`.
5. **Un reagendamiento por abono**: función `fn_validar_reagendamiento_disponible` compara abonos pagados vs reagendamientos.
6. **Transiciones estado_caja**: trigger valida tabla 1.4 (`Solo cotizando → Abono pendiente/Cancelado`, etc.).
7. **Saldo pendiente**: `saldo_pendiente = monto_cotizado - SUM(pagos válidos)`.
8. **RLS**: Dueño accede a todo; Tatuador solo a registros donde `id_tatuador = auth.uid()` o `id_usuario_creador = auth.uid()`.

## 4. Archivos Entregados

- `database/schema.sql`: esquema completo con tablas, índices, constraints, funciones, triggers, políticas RLS y vistas.
