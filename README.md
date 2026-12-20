# Juampa Tattoo - ERP de Estudio de Tatuajes

## Descripción del sistema

Sistema de gestión para estudio de tatuajes desarrollado en Streamlit con conexión directa a Supabase (PostgreSQL), sin FastAPI. Permite administrar usuarios, clientes, tatuajes, cotizaciones, pagos, citas, agenda, reactivaciones por WhatsApp, reportes y carga masiva de planillas desde Excel.

### Módulos funcionales

- **Acceso**: login y recuperación de contraseña mediante Supabase Auth.
- **Inicio**: dashboard con KPIs, embudo de cotizaciones, seguimientos pendientes y próximas sesiones.
- **Formulario**: registro de clientes, tatuajes, cotizaciones, pagos y agenda.
- **Consulta**: listado de clientes, cotizaciones, citas y seguimientos.
- **Carga planilla**: importación masiva desde Excel con validación fila por fila.
- **Descarga reporte**: reporte mensual en Excel (solo dueño).
- **Seguimientos**: reactivaciones, recordatorios de cita y encuestas de satisfacción por WhatsApp.
- **Gestión de usuarios**: crear, activar y desactivar cuentas de tatuador (solo dueño).
- **Mi cuenta**: cambio de clave de acceso.

## Arquitectura

- **Frontend**: Streamlit 1.66.1 (Python), interfaz en modo oscuro, responsive móvil y desktop. Archivo de entrada: `frontend/streamlit/main.py`.
- **Backend**: Python con `psycopg` (v3.3.8) para conexión directa a PostgreSQL. Servicios en `backend/app/services` que reciben `(db, user)`.
- **Base de datos**: Supabase (PostgreSQL cloud) con RLS (Row Level Security), CHECK, NOT NULL, UNIQUE y llaves foráneas. Esquema en `Database/schema.sql`.
- **Autenticación**: Supabase Auth con roles `dueno` y `tatuador`.
- **Mensajería**: WhatsApp mediante enlaces dinámicos `wa.me`.
- **Analítica**: Data Studio para reportes y visualización de datos.
- **Control de versiones**: GitHub para el código fuente.

## Requisitos

- Python 3
- Conexión a una instancia de Supabase (PostgreSQL)
- Variables de entorno configuradas (ver sección Instalación)

## Instalación y ejecución local

1. Clonar el repositorio.
2. Crear un entorno virtual e instalar dependencias:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

3. Configurar las variables de entorno en un archivo `.env` en la raíz del proyecto (o en `backend/.env`):

```
SUPABASE_DB_URL=
SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_ROLE_KEY=
```

Solo se indican los nombres de las variables. Los valores deben obtenerse de la configuración del proyecto en Supabase y no deben incluirse en el repositorio.

4. Ejecutar la aplicación:

```bash
streamlit run frontend/streamlit/main.py
```

## Base de datos

### Esquema

Ejecutar `Database/schema.sql` contra la instancia de Supabase para crear las tablas, índices, funciones, triggers, políticas RLS, vistas y datos iniciales (motivos).

### Migraciones

Las migraciones se encuentran en `Database/migrations/` y deben aplicarse en el siguiente orden numérico:

1. `001_importacion_filas.sql`
2. `002_limpiar_indices_agenda.sql`
3. `003_corregir_vistas.sql`
4. `004_encuesta_entero.sql`
5. `005_reagendamiento_historial.sql`
6. `006_vista_ds.sql`
7. `007_solicitudes_clave.sql`
8. `008_vistas_security_invoker.sql`
9. `009_mayoria_edad.sql`
10. `010_normalizar_telefonos.sql`
11. `011_importes_sin_cancelados.sql`

## Primer usuario dueño

Crear el primer usuario con rol `dueno` directamente en la tabla `public.usuarios` de la base de datos, o a través del panel de administración de Supabase, antes de acceder por primera vez a la aplicación.

## Despliegue en Streamlit Cloud

1. Subir el código a un repositorio de GitHub.
2. Conectar el repositorio en Streamlit Cloud.
3. Configurar el archivo de entrada como `frontend/streamlit/main.py`.
4. Agregar las variables de entorno (`SUPABASE_DB_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`) en la sección de Secrets de Streamlit Cloud.
5. Ejecutar `Database/schema.sql` y las migraciones en orden contra la instancia de Supabase de producción.
6. Desplegar la aplicación.

## Traspaso a la cuenta del socio

Los siguientes pasos deben realizarse para transferir la titularidad del proyecto:

1. **GitHub**: transferir la propiedad del repositorio a la cuenta de GitHub del socio o agregar al socio como colaborador con permisos de administrador y cambiar el propietario.
2. **Supabase**: transferir el proyecto de Supabase a la organización o cuenta del socio, o agregar al socio como propietario de la organización/proyecto.
3. **Streamlit**: transferir la aplicación de Streamlit Cloud a la cuenta del socio o agregar al socio como administrador de la aplicación y cambiar el propietario.
4. **Data Studio**: transferir los informes y fuentes de datos de Data Studio a la cuenta del socio o compartir con permisos de propietario y cambiar el administrador.
5. **Credenciales**: rotar y entregar las credenciales de Supabase, Streamlit y cualquier servicio asociado al socio. No compartir credenciales por canales no seguros.
6. **Variables de entorno**: asegurar que el socio tenga acceso a los valores de las variables de entorno necesarias para el despliegue y operación del sistema.

## Reglas de negocio inamovibles

- Agenda lunes a domingo, bloques fijos 10:00, 13:00, 16:00 y 18:00.
- Único `(fecha, bloque, id_tatuador)` para citas Agendada/Reagendada.
- Abono mínimo de $20.000 para confirmar cita.
- Un reagendamiento por abono pagado.
- Transiciones de `estado_caja` según la tabla de transiciones permitidas.
- Solo el dueño descarga reportes y gestiona usuarios.
