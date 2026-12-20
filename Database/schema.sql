-- ============================================================================
-- Juampa Tattoo - Supabase Schema Completo
-- Fase 1: Diseño de Base de Datos
-- ============================================================================

-- ============================================================================
-- 1. TABLAS
-- ============================================================================

-- Tabla: usuarios (Autenticación y Roles RLS)
CREATE TABLE public.usuarios (
  id_usuario uuid NOT NULL DEFAULT gen_random_uuid(),
  nombre character varying(50) NOT NULL,
  correo character varying NOT NULL UNIQUE,
  rol character varying NOT NULL CHECK (rol IN ('dueno', 'tatuador')),
  activo boolean DEFAULT true,
  created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT usuarios_pkey PRIMARY KEY (id_usuario),
  CONSTRAINT usuarios_nombre_length CHECK (char_length(nombre) BETWEEN 1 AND 50)
);

-- Tabla: clientes (Ficha del Cliente y Segmentación)
CREATE TABLE public.clientes (
  id_cliente uuid NOT NULL DEFAULT gen_random_uuid(),
  nombre character varying(50) NOT NULL,
  apellido character varying(50) NOT NULL,
  telefono character varying NOT NULL UNIQUE CHECK (telefono ~ '^\+?[0-9]{8,15}$'),
  correo character varying NOT NULL CHECK (correo ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
  instagram character varying CHECK (instagram IS NULL OR instagram !~ '\s'),
  sexo character varying CHECK (sexo IN ('Mujer', 'Hombre', 'No Especifica')),
  edad integer CHECK (edad IS NULL OR edad BETWEEN 14 AND 100),
  ciudad character varying CHECK (ciudad IN ('Coquimbo', 'La Serena', 'Santiago', 'Otra Ciudad')),
  medio_contacto character varying CHECK (medio_contacto IN ('Instagram', 'WhatsApp', 'Recomendación')),
  fecha_nacimiento date,
  autorizacion_tutor boolean NOT NULL DEFAULT false,
  id_usuario_creador uuid NOT NULL,
  created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT clientes_pkey PRIMARY KEY (id_cliente),
  CONSTRAINT clientes_id_usuario_creador_fkey FOREIGN KEY (id_usuario_creador) REFERENCES public.usuarios(id_usuario)
);

-- Tabla: tatuajes (Especificación Técnica del Diseño)
CREATE TABLE public.tatuajes (
  id_tatuaje uuid NOT NULL DEFAULT gen_random_uuid(),
  estilo character varying NOT NULL CHECK (estilo IN ('Anime', 'Tradicional', 'Fineline', 'Blackwork', 'Realismo')),
  categoria character varying,
  zona_cuerpo character varying NOT NULL CHECK (zona_cuerpo IN ('Brazo', 'Antebrazo', 'Pierna', 'Espalda', 'Pecho', 'Costillas')),
  tamano character varying NOT NULL CHECK (tamano IN ('Pequeño (<5cm)', 'Mediano (5-15cm)', 'Grande (>15cm)')),
  CONSTRAINT tatuajes_pkey PRIMARY KEY (id_tatuaje)
);

-- Tabla: motivos (Catálogo de Cancelaciones y Reprogramaciones)
CREATE TABLE public.motivos (
  id_motivo integer NOT NULL GENERATED ALWAYS AS IDENTITY,
  descripcion character varying NOT NULL CHECK (descripcion IN (
    'Cliente no asistió',
    'Reprogramación por cliente',
    'Imprevisto del tatuador',
    'Sin respuesta a confirmación',
    'Abono retenido por reagendamiento excedido'
  )),
  CONSTRAINT motivos_pkey PRIMARY KEY (id_motivo)
);

-- Tabla: cotizaciones (Registro Comercial y Presupuesto - Tabla de Hechos)
CREATE TABLE public.cotizaciones (
  id_cotizacion uuid NOT NULL DEFAULT gen_random_uuid(),
  id_cliente uuid NOT NULL,
  id_tatuaje uuid NOT NULL,
  id_tatuador uuid NOT NULL,
  monto_cotizado numeric NOT NULL CHECK (monto_cotizado > 0),
  estado_caja character varying NOT NULL CHECK (estado_caja IN (
    'Solo cotizando',
    'Abono pendiente',
    'Abonado/confirmado',
    'Cancelado',
    'Finalizado'
  )),
  observaciones text CHECK (char_length(observaciones) <= 500),
  resultado_encuesta integer CHECK (resultado_encuesta IS NULL OR resultado_encuesta BETWEEN 1 AND 5),
  created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT cotizaciones_pkey PRIMARY KEY (id_cotizacion),
  CONSTRAINT cotizaciones_id_cliente_fkey FOREIGN KEY (id_cliente) REFERENCES public.clientes(id_cliente),
  CONSTRAINT cotizaciones_id_tatuaje_fkey FOREIGN KEY (id_tatuaje) REFERENCES public.tatuajes(id_tatuaje),
  CONSTRAINT cotizaciones_id_tatuador_fkey FOREIGN KEY (id_tatuador) REFERENCES public.usuarios(id_usuario)
);

-- Tabla: citas (Reserva de Bloques Horarios y Reagendamientos)
CREATE TABLE public.citas (
  id_cita uuid NOT NULL DEFAULT gen_random_uuid(),
  id_cotizacion uuid NOT NULL,
  fecha_cita date NOT NULL,
  hora_bloque time without time zone NOT NULL CHECK (hora_bloque IN ('10:00:00', '13:00:00', '16:00:00', '18:00:00')),
  estado_cita character varying NOT NULL CHECK (estado_cita IN ('Agendada', 'Reagendada', 'Cancelada', 'Atendida')),
  id_motivo integer,
  id_tatuador uuid NOT NULL,
  es_reagendamiento boolean NOT NULL DEFAULT false,
  created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT citas_pkey PRIMARY KEY (id_cita),
  CONSTRAINT citas_id_cotizacion_fkey FOREIGN KEY (id_cotizacion) REFERENCES public.cotizaciones(id_cotizacion),
  CONSTRAINT citas_id_motivo_fkey FOREIGN KEY (id_motivo) REFERENCES public.motivos(id_motivo),
  CONSTRAINT citas_id_tatuador_fkey FOREIGN KEY (id_tatuador) REFERENCES public.usuarios(id_usuario),
  CONSTRAINT citas_fecha_lunes_domingo CHECK (EXTRACT(ISODOW FROM fecha_cita) BETWEEN 1 AND 7),
  CONSTRAINT citas_motivo_requerido CHECK (
    (estado_cita IN ('Cancelada', 'Reagendada') AND id_motivo IS NOT NULL)
    OR (estado_cita NOT IN ('Cancelada', 'Reagendada'))
  )
);

-- Tabla: pagos (Movimientos Independientes de Dinero - Tabla de Hechos)
CREATE TABLE public.pagos (
  id_pago uuid NOT NULL DEFAULT gen_random_uuid(),
  id_cotizacion uuid NOT NULL,
  monto numeric NOT NULL CHECK (monto > 0),
  tipo_pago character varying NOT NULL CHECK (tipo_pago IN ('Abono', 'Saldo', 'Nuevo Abono')),
  fecha_pago timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
  id_usuario_registra uuid NOT NULL,
  CONSTRAINT pagos_pkey PRIMARY KEY (id_pago),
  CONSTRAINT pagos_id_cotizacion_fkey FOREIGN KEY (id_cotizacion) REFERENCES public.cotizaciones(id_cotizacion),
  CONSTRAINT pagos_id_usuario_registra_fkey FOREIGN KEY (id_usuario_registra) REFERENCES public.usuarios(id_usuario),
  CONSTRAINT pagos_abono_minimo CHECK (
    (tipo_pago IN ('Abono', 'Nuevo Abono') AND monto >= 20000)
    OR (tipo_pago = 'Saldo')
  )
);

-- Tabla: reactivaciones (Embudo Comercial y Seguimiento)
CREATE TABLE public.reactivaciones (
  id_reactivacion uuid NOT NULL DEFAULT gen_random_uuid(),
  id_cotizacion uuid NOT NULL,
  tipo_mensaje character varying NOT NULL CHECK (tipo_mensaje IN (
    'Reactivacion Cotizacion',
    'Recordatorio Dia Previo',
    'Encuesta Satisfaccion'
  )),
  fecha_generacion timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
  fecha_confirmado_envio timestamp with time zone,
  id_usuario_confirma uuid,
  id_motivo_cierre integer,
  CONSTRAINT reactivaciones_pkey PRIMARY KEY (id_reactivacion),
  CONSTRAINT reactivaciones_id_cotizacion_fkey FOREIGN KEY (id_cotizacion) REFERENCES public.cotizaciones(id_cotizacion),
  CONSTRAINT reactivaciones_id_usuario_confirma_fkey FOREIGN KEY (id_usuario_confirma) REFERENCES public.usuarios(id_usuario),
  CONSTRAINT reactivaciones_id_motivo_cierre_fkey FOREIGN KEY (id_motivo_cierre) REFERENCES public.motivos(id_motivo)
);

-- Registro de filas importadas para impedir duplicados al volver a cargar una planilla.
CREATE TABLE public.importacion_filas (
  id_fila uuid NOT NULL,
  huella_contenido character(64) NOT NULL CHECK (huella_contenido ~ '^[0-9a-f]{64}$'),
  id_cotizacion uuid NOT NULL UNIQUE,
  id_usuario_importa uuid NOT NULL,
  created_at timestamp with time zone NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT importacion_filas_pkey PRIMARY KEY (id_fila),
  CONSTRAINT importacion_filas_id_cotizacion_fkey
    FOREIGN KEY (id_cotizacion) REFERENCES public.cotizaciones(id_cotizacion),
  CONSTRAINT importacion_filas_id_usuario_importa_fkey
    FOREIGN KEY (id_usuario_importa) REFERENCES public.usuarios(id_usuario)
);

-- ============================================================================
-- 2. ÍNDICES
-- ============================================================================

-- Índice único parcial para agenda: un tatuador no puede tener dos citas activas
-- en la misma fecha y hora. Permite simultaneidad entre tatuadores distintos.
CREATE UNIQUE INDEX idx_citas_agenda_unica_activa
  ON public.citas (fecha_cita, hora_bloque, id_tatuador)
  WHERE estado_cita IN ('Agendada', 'Reagendada');

-- Índice de rendimiento para consultas de agenda ordenadas por fecha y bloque.
-- No impone unicidad; esa regla corresponde al índice parcial anterior.
CREATE INDEX IF NOT EXISTS idx_citas_fecha_bloque
  ON public.citas (fecha_cita, hora_bloque);

-- Índices para consultas por fecha, seguridad por tatuador y otras búsquedas.
CREATE INDEX idx_cotizaciones_estado_caja ON public.cotizaciones(estado_caja);
CREATE INDEX idx_cotizaciones_tatuador ON public.cotizaciones(id_tatuador);
CREATE INDEX idx_cotizaciones_cliente ON public.cotizaciones(id_cliente);
CREATE INDEX idx_citas_fecha ON public.citas(fecha_cita);
CREATE INDEX idx_citas_tatuador ON public.citas(id_tatuador);
CREATE INDEX idx_pagos_cotizacion ON public.pagos(id_cotizacion);
CREATE INDEX idx_pagos_fecha ON public.pagos(fecha_pago);
CREATE INDEX idx_reactivaciones_cotizacion ON public.reactivaciones(id_cotizacion);
CREATE INDEX idx_clientes_telefono ON public.clientes(telefono);
CREATE INDEX idx_usuarios_rol ON public.usuarios(rol);

-- ============================================================================
-- 3. FUNCIONES
-- ============================================================================

-- Función: validar transición de estado_caja según tabla 1.4
CREATE OR REPLACE FUNCTION public.fn_validar_transicion_estado_caja()
RETURNS TRIGGER AS $$
BEGIN
  IF TG_OP = 'UPDATE' THEN
    IF NEW.estado_caja <> OLD.estado_caja THEN
      CASE OLD.estado_caja
        WHEN 'Solo cotizando' THEN
          IF NEW.estado_caja NOT IN ('Abono pendiente', 'Cancelado') THEN
            RAISE EXCEPTION 'Transición no permitida: de % a %.', OLD.estado_caja, NEW.estado_caja;
          END IF;
        WHEN 'Abono pendiente' THEN
          IF NEW.estado_caja NOT IN ('Abonado/confirmado', 'Cancelado') THEN
            RAISE EXCEPTION 'Transición no permitida: de % a %.', OLD.estado_caja, NEW.estado_caja;
          END IF;
        WHEN 'Abonado/confirmado' THEN
          IF NEW.estado_caja NOT IN ('Finalizado', 'Cancelado') THEN
            RAISE EXCEPTION 'Transición no permitida: de % a %.', OLD.estado_caja, NEW.estado_caja;
          END IF;
        WHEN 'Finalizado' THEN
          RAISE EXCEPTION 'Transición no permitida: % es estado final.', OLD.estado_caja;
        WHEN 'Cancelado' THEN
          RAISE EXCEPTION 'Transición no permitida: % no se puede modificar.', OLD.estado_caja;
        ELSE
          RAISE EXCEPTION 'Estado origen desconocido: %.', OLD.estado_caja;
      END CASE;
    END IF;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Función: validar reagendamiento disponible (un reagendamiento por abono, INSERT y UPDATE)
CREATE OR REPLACE FUNCTION public.fn_validar_reagendamiento_disponible()
RETURNS TRIGGER AS $$
DECLARE
  total_abonos numeric;
  total_reagendamientos integer;
  id_cot_actual uuid;
BEGIN
  IF TG_OP IN ('INSERT', 'UPDATE') THEN
    IF NEW.estado_cita = 'Reagendada' THEN
      SELECT id_cotizacion INTO id_cot_actual FROM public.cotizaciones WHERE id_cotizacion = NEW.id_cotizacion;
      
      -- Contar abonos pagados (tipo_pago = 'Abono' o 'Nuevo Abono')
      SELECT COALESCE(SUM(monto), 0) / 20000 INTO total_abonos
      FROM public.pagos
      WHERE id_cotizacion = NEW.id_cotizacion
        AND tipo_pago IN ('Abono', 'Nuevo Abono');
      
      -- Contar reagendamientos previos de esta cotización (excluyendo la cita actual)
      SELECT COUNT(*) INTO total_reagendamientos
      FROM public.citas
      WHERE id_cotizacion = NEW.id_cotizacion
        AND es_reagendamiento
        AND id_cita <> NEW.id_cita;
      
      IF total_reagendamientos >= FLOOR(total_abonos) THEN
        RAISE EXCEPTION 'Este abono ya cubrió un reagendamiento. Se requiere un nuevo abono de $20.000.';
      END IF;

      NEW.es_reagendamiento := true;
    END IF;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Función: validar mayoría de edad en clientes
CREATE OR REPLACE FUNCTION public.fn_validar_mayoria_edad()
RETURNS TRIGGER AS $$
BEGIN
  IF TG_OP IN ('INSERT', 'UPDATE') THEN
    IF NEW.fecha_nacimiento IS NOT NULL
       AND NEW.fecha_nacimiento > (CURRENT_DATE - INTERVAL '18 years')::date
       AND NOT NEW.autorizacion_tutor THEN
      RAISE EXCEPTION 'El cliente es menor de 18 años. Registra la autorización del tutor para continuar.';
    END IF;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Función: calcular saldo pendiente de una cotización
CREATE OR REPLACE FUNCTION public.fn_calcular_saldo_pendiente(p_id_cotizacion uuid)
RETURNS numeric AS $$
DECLARE
  v_monto_cotizado numeric;
  v_total_pagos numeric;
BEGIN
  SELECT monto_cotizado INTO v_monto_cotizado
  FROM public.cotizaciones
  WHERE id_cotizacion = p_id_cotizacion;
  
  SELECT COALESCE(SUM(monto), 0) INTO v_total_pagos
  FROM public.pagos
  WHERE id_cotizacion = p_id_cotizacion;
  
  RETURN v_monto_cotizado - v_total_pagos;
END;
$$ LANGUAGE plpgsql;

-- Función: verificar si un bloque está disponible para un tatuador
CREATE OR REPLACE FUNCTION public.fn_bloque_disponible(
  p_fecha_cita date,
  p_hora_bloque time without time zone,
  p_id_tatuador uuid,
  p_id_cita_excluir uuid DEFAULT NULL
)
RETURNS boolean AS $$
DECLARE
  v_count integer;
BEGIN
  SELECT COUNT(*) INTO v_count
  FROM public.citas
  WHERE fecha_cita = p_fecha_cita
    AND hora_bloque = p_hora_bloque
    AND id_tatuador = p_id_tatuador
    AND estado_cita IN ('Agendada', 'Reagendada')
    AND (p_id_cita_excluir IS NULL OR id_cita <> p_id_cita_excluir);
  
  RETURN v_count = 0;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 4. TRIGGERS
-- ============================================================================

-- Trigger: validar transición de estado_caja en cotizaciones
CREATE TRIGGER trg_validar_transicion_estado_caja
  BEFORE UPDATE OF estado_caja ON public.cotizaciones
  FOR EACH ROW
  EXECUTE FUNCTION public.fn_validar_transicion_estado_caja();

-- Trigger: validar reagendamiento disponible en citas
CREATE TRIGGER trg_validar_reagendamiento_disponible
  BEFORE INSERT OR UPDATE ON public.citas
  FOR EACH ROW
  EXECUTE FUNCTION public.fn_validar_reagendamiento_disponible();

-- Trigger: validar mayoría de edad en clientes
DROP TRIGGER IF EXISTS trg_validar_mayoria_edad ON public.clientes;
CREATE TRIGGER trg_validar_mayoria_edad
  BEFORE INSERT OR UPDATE OF fecha_nacimiento, autorizacion_tutor
  ON public.clientes
  FOR EACH ROW
  EXECUTE FUNCTION public.fn_validar_mayoria_edad();

-- ============================================================================
-- 5. ROW LEVEL SECURITY (RLS)
-- ============================================================================

-- Habilitar RLS en todas las tablas
ALTER TABLE public.usuarios ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.clientes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tatuajes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.motivos ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.cotizaciones ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.citas ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.pagos ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reactivaciones ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.importacion_filas ENABLE ROW LEVEL SECURITY;

-- Políticas para usuarios
CREATE POLICY pol_usuarios_dueno_todo ON public.usuarios
  FOR ALL TO authenticated
  USING (
    EXISTS (SELECT 1 FROM public.usuarios u2 WHERE u2.id_usuario = auth.uid() AND u2.rol = 'dueno')
  )
  WITH CHECK (
    EXISTS (SELECT 1 FROM public.usuarios u2 WHERE u2.id_usuario = auth.uid() AND u2.rol = 'dueno')
  );

CREATE POLICY pol_usuarios_tatuador_propio ON public.usuarios
  FOR SELECT TO authenticated
  USING (id_usuario = auth.uid());

-- Políticas para clientes
CREATE POLICY pol_clientes_dueno_todo ON public.clientes
  FOR ALL TO authenticated
  USING (
    EXISTS (SELECT 1 FROM public.usuarios u2 WHERE u2.id_usuario = auth.uid() AND u2.rol = 'dueno')
  );

CREATE POLICY pol_clientes_tatuador_creador ON public.clientes
  FOR ALL TO authenticated
  USING (id_usuario_creador = auth.uid());

CREATE POLICY pol_clientes_tatuador_ver ON public.clientes
  FOR SELECT TO authenticated
  USING (
    EXISTS (
      SELECT 1 FROM public.cotizaciones c
      WHERE c.id_cliente = clientes.id_cliente
        AND c.id_tatuador = auth.uid()
    )
  );

-- Políticas para tatuajes
CREATE POLICY pol_tatuajes_dueno_todo ON public.tatuajes
  FOR ALL TO authenticated
  USING (
    EXISTS (SELECT 1 FROM public.usuarios u2 WHERE u2.id_usuario = auth.uid() AND u2.rol = 'dueno')
  );

CREATE POLICY pol_tatuajes_tatuador_ver ON public.tatuajes
  FOR SELECT TO authenticated
  USING (
    EXISTS (
      SELECT 1 FROM public.cotizaciones c
      WHERE c.id_tatuaje = tatuajes.id_tatuaje
        AND c.id_tatuador = auth.uid()
    )
  );

-- Políticas para motivos (lectura para todos los autenticados)
CREATE POLICY pol_motivos_ver_todos ON public.motivos
  FOR SELECT TO authenticated
  USING (true);

-- Políticas para cotizaciones
CREATE POLICY pol_cotizaciones_dueno_todo ON public.cotizaciones
  FOR ALL TO authenticated
  USING (
    EXISTS (SELECT 1 FROM public.usuarios u2 WHERE u2.id_usuario = auth.uid() AND u2.rol = 'dueno')
  );

CREATE POLICY pol_cotizaciones_tatuador_propio ON public.cotizaciones
  FOR ALL TO authenticated
  USING (id_tatuador = auth.uid());

-- Políticas para citas
CREATE POLICY pol_citas_dueno_todo ON public.citas
  FOR ALL TO authenticated
  USING (
    EXISTS (SELECT 1 FROM public.usuarios u2 WHERE u2.id_usuario = auth.uid() AND u2.rol = 'dueno')
  );

CREATE POLICY pol_citas_tatuador_propio ON public.citas
  FOR ALL TO authenticated
  USING (id_tatuador = auth.uid());

-- Políticas para pagos
CREATE POLICY pol_pagos_dueno_todo ON public.pagos
  FOR ALL TO authenticated
  USING (
    EXISTS (SELECT 1 FROM public.usuarios u2 WHERE u2.id_usuario = auth.uid() AND u2.rol = 'dueno')
  );

CREATE POLICY pol_pagos_tatuador_propio ON public.pagos
  FOR ALL TO authenticated
  USING (
    EXISTS (
      SELECT 1 FROM public.cotizaciones c
      WHERE c.id_cotizacion = pagos.id_cotizacion
        AND c.id_tatuador = auth.uid()
    )
  );

-- Políticas para reactivaciones
CREATE POLICY pol_reactivaciones_dueno_todo ON public.reactivaciones
  FOR ALL TO authenticated
  USING (
    EXISTS (SELECT 1 FROM public.usuarios u2 WHERE u2.id_usuario = auth.uid() AND u2.rol = 'dueno')
  );

CREATE POLICY pol_reactivaciones_tatuador_propio ON public.reactivaciones
  FOR ALL TO authenticated
  USING (
    EXISTS (
      SELECT 1 FROM public.cotizaciones c
      WHERE c.id_cotizacion = reactivaciones.id_cotizacion
        AND c.id_tatuador = auth.uid()
    )
  );

CREATE POLICY pol_importacion_filas_dueno_todo ON public.importacion_filas
  FOR ALL TO authenticated
  USING (
    EXISTS (SELECT 1 FROM public.usuarios u2 WHERE u2.id_usuario = auth.uid() AND u2.rol = 'dueno')
  )
  WITH CHECK (
    EXISTS (SELECT 1 FROM public.usuarios u2 WHERE u2.id_usuario = auth.uid() AND u2.rol = 'dueno')
  );

CREATE POLICY pol_importacion_filas_tatuador_propio ON public.importacion_filas
  FOR ALL TO authenticated
  USING (id_usuario_importa = auth.uid())
  WITH CHECK (id_usuario_importa = auth.uid());

-- ============================================================================
-- 6. VISTAS PARA REPORTES
-- ============================================================================

-- Vista: reporte de cotizaciones con datos completos (subconsultas agregadas por separado)
CREATE VIEW public.vw_reporte_cotizaciones AS
WITH pagos_agregados AS (
  SELECT id_cotizacion, COALESCE(SUM(monto), 0) AS total_pagado
  FROM public.pagos
  GROUP BY id_cotizacion
),
citas_agregadas AS (
  SELECT id_cotizacion,
         COUNT(*) AS total_citas,
         COUNT(CASE WHEN estado_cita = 'Atendida' THEN 1 END) AS citas_atendidas
  FROM public.citas
  GROUP BY id_cotizacion
)
SELECT
  c.id_cotizacion,
  c.id_cliente,
  cli.nombre AS cliente_nombre,
  cli.apellido AS cliente_apellido,
  cli.telefono AS cliente_telefono,
  cli.correo AS cliente_correo,
  c.id_tatuaje,
  t.estilo,
  t.categoria,
  t.zona_cuerpo,
  t.tamano,
  c.id_tatuador,
  u.nombre AS tatuador_nombre,
  u.rol AS tatuador_rol,
  c.monto_cotizado,
  c.estado_caja,
  c.observaciones,
  c.resultado_encuesta,
  c.created_at AS fecha_cotizacion,
  COALESCE(pa.total_pagado, 0) AS total_pagado,
  (c.monto_cotizado - COALESCE(pa.total_pagado, 0)) AS saldo_pendiente,
  COALESCE(ca.total_citas, 0) AS total_citas,
  COALESCE(ca.citas_atendidas, 0) AS citas_atendidas
FROM public.cotizaciones c
LEFT JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
LEFT JOIN public.tatuajes t ON c.id_tatuaje = t.id_tatuaje
LEFT JOIN public.usuarios u ON c.id_tatuador = u.id_usuario
LEFT JOIN pagos_agregados pa ON c.id_cotizacion = pa.id_cotizacion
LEFT JOIN citas_agregadas ca ON c.id_cotizacion = ca.id_cotizacion;

-- Vista: origen de datos para KPIs del dashboard (excluye Cancelado, pagos agregados por cotización)
CREATE VIEW public.vw_ds_cotizaciones AS
SELECT
  c.id_cotizacion,
  c.id_cliente,
  c.id_tatuaje,
  c.id_tatuador,
  c.monto_cotizado,
  c.estado_caja,
  c.observaciones,
  c.resultado_encuesta,
  c.created_at,
  COALESCE(SUM(p.monto), 0) AS total_pagado
FROM public.cotizaciones c
LEFT JOIN public.pagos p ON p.id_cotizacion = c.id_cotizacion
WHERE c.estado_caja <> 'Cancelado'
GROUP BY c.id_cotizacion, c.id_cliente, c.id_tatuaje, c.id_tatuador,
         c.monto_cotizado, c.estado_caja, c.observaciones, c.resultado_encuesta, c.created_at;

-- Vista: métricas del dashboard (KPIs) construida sobre vw_ds_cotizaciones
CREATE VIEW public.vw_dashboard_kpis AS
WITH reactivadas AS (
  SELECT COUNT(DISTINCT r.id_cotizacion) AS reactivadas
  FROM public.reactivaciones r
  WHERE r.tipo_mensaje = 'Reactivacion Cotizacion'
),
reactivadas_enviadas_cte AS (
  SELECT COUNT(*) AS reactivadas_enviadas
  FROM public.reactivaciones
  WHERE tipo_mensaje = 'Reactivacion Cotizacion'
    AND fecha_confirmado_envio IS NOT NULL
)
SELECT
  COALESCE(SUM(d.monto_cotizado), 0) AS total_cotizado,
  COALESCE(SUM(d.total_pagado), 0) AS total_pagado,
  (COALESCE(SUM(d.monto_cotizado), 0) - COALESCE(SUM(d.total_pagado), 0)) AS cuentas_por_cobrar,
  CASE WHEN COUNT(*) > 0 THEN COUNT(*) FILTER (WHERE d.estado_caja IN ('Abonado/confirmado', 'Finalizado'))::numeric / COUNT(*) ELSE 0 END AS tasa_reserva,
  COUNT(*) AS cotizaciones_total,
  COUNT(*) FILTER (WHERE d.estado_caja IN ('Abonado/confirmado', 'Finalizado')) AS cotizaciones_reservadas,
  COUNT(*) FILTER (
    WHERE d.estado_caja IN ('Solo cotizando', 'Abono pendiente')
      AND (CURRENT_DATE - d.created_at::date) > 3
  ) AS sin_abono_3_dias,
  rc.reactivadas,
  CASE WHEN re.reactivadas_enviadas > 0 THEN rc.reactivadas::numeric / re.reactivadas_enviadas ELSE 0 END AS tasa_reactivacion
FROM public.vw_ds_cotizaciones d
CROSS JOIN reactivadas rc
CROSS JOIN reactivadas_enviadas_cte re;

-- Vista: importes por estilo (sin duplicación de filas por pagos, excluye Cancelado)
CREATE VIEW public.vw_importes_por_estilo AS
WITH pagos_agregados AS (
  SELECT id_cotizacion, COALESCE(SUM(monto), 0) AS total_pagado
  FROM public.pagos
  GROUP BY id_cotizacion
)
SELECT
  t.estilo,
  COUNT(c.id_cotizacion) AS total_cotizaciones,
  COALESCE(SUM(c.monto_cotizado), 0) AS total_cotizado,
  COALESCE(SUM(pa.total_pagado), 0) AS total_pagado,
  (COALESCE(SUM(c.monto_cotizado), 0) - COALESCE(SUM(pa.total_pagado), 0)) AS saldo_pendiente
FROM public.cotizaciones c
LEFT JOIN public.tatuajes t ON c.id_tatuaje = t.id_tatuaje
LEFT JOIN pagos_agregados pa ON c.id_cotizacion = pa.id_cotizacion
WHERE c.estado_caja <> 'Cancelado'
GROUP BY t.estilo;

-- Vista: citas por tatuador y fecha (agenda)
CREATE OR REPLACE VIEW public.vw_agenda_tatuador AS
SELECT
  ci.id_cita,
  ci.id_cotizacion,
  ci.fecha_cita,
  ci.hora_bloque,
  ci.estado_cita,
  ci.id_motivo,
  m.descripcion AS motivo_descripcion,
  ci.id_tatuador,
  u.nombre AS tatuador_nombre,
  c.id_cliente,
  cli.nombre AS cliente_nombre,
  cli.apellido AS cliente_apellido,
  c.monto_cotizado,
  c.estado_caja
FROM public.citas ci
LEFT JOIN public.motivos m ON ci.id_motivo = m.id_motivo
LEFT JOIN public.usuarios u ON ci.id_tatuador = u.id_usuario
LEFT JOIN public.cotizaciones c ON ci.id_cotizacion = c.id_cotizacion
LEFT JOIN public.clientes cli ON c.id_cliente = cli.id_cliente;

-- Vista: cotizaciones que requieren seguimiento (estancadas > 3 días)
CREATE OR REPLACE VIEW public.vw_cotizaciones_seguimiento AS
SELECT
  c.id_cotizacion,
  cli.nombre AS cliente_nombre,
  cli.apellido AS cliente_apellido,
  cli.telefono,
  c.monto_cotizado,
  c.estado_caja,
  c.created_at,
  (CURRENT_DATE - c.created_at::date) AS dias_sin_abono
FROM public.cotizaciones c
JOIN public.clientes cli ON c.id_cliente = cli.id_cliente
WHERE c.estado_caja IN ('Solo cotizando', 'Abono pendiente')
  AND (CURRENT_DATE - c.created_at::date) > 3;

-- Vista: historial de pagos por cotización con saldo acumulado
CREATE VIEW public.vw_historial_pagos AS
SELECT
  p.id_pago,
  p.id_cotizacion,
  c.estado_caja,
  p.monto,
  p.tipo_pago,
  p.fecha_pago,
  u.nombre AS usuario_registra,
  (c.monto_cotizado - COALESCE(SUM(p.monto) OVER (
    PARTITION BY p.id_cotizacion
    ORDER BY p.fecha_pago, p.id_pago
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
  ), 0)) AS saldo_despues_pago
FROM public.pagos p
JOIN public.cotizaciones c ON p.id_cotizacion = c.id_cotizacion
JOIN public.usuarios u ON p.id_usuario_registra = u.id_usuario;

ALTER VIEW public.vw_dashboard_kpis SET (security_invoker = true);
ALTER VIEW public.vw_ds_cotizaciones SET (security_invoker = true);
ALTER VIEW public.vw_historial_pagos SET (security_invoker = true);
ALTER VIEW public.vw_importes_por_estilo SET (security_invoker = true);
ALTER VIEW IF EXISTS public.vw_looker_reactivaciones SET (security_invoker = true);
ALTER VIEW public.vw_reporte_cotizaciones SET (security_invoker = true);

-- ============================================================================
-- 7. SEMILLAS (SEED) - Datos iniciales de motivos
-- ============================================================================

INSERT INTO public.motivos (descripcion) VALUES
  ('Cliente no asistió'),
  ('Reprogramación por cliente'),
  ('Imprevisto del tatuador'),
  ('Sin respuesta a confirmación'),
  ('Abono retenido por reagendamiento excedido')
ON CONFLICT (id_motivo) DO NOTHING;

-- ============================================================================
-- FIN DEL SCHEMA
-- ============================================================================