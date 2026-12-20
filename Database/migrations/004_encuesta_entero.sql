BEGIN;

DROP VIEW IF EXISTS public.vw_reporte_cotizaciones;

ALTER TABLE public.cotizaciones ALTER COLUMN resultado_encuesta DROP DEFAULT;

DO $$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = 'cotizaciones'
      AND column_name = 'resultado_encuesta'
      AND data_type <> 'integer'
  ) THEN
    ALTER TABLE public.cotizaciones
    ALTER COLUMN resultado_encuesta TYPE integer
    USING (
      CASE WHEN resultado_encuesta ~ '^[1-5]$' THEN resultado_encuesta::integer ELSE NULL END
    );
  END IF;
END $$;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1
    FROM pg_constraint
    WHERE conname = 'cotizaciones_resultado_encuesta_check'
      AND conrelid = 'public.cotizaciones'::regclass
  ) THEN
    ALTER TABLE public.cotizaciones
      ADD CONSTRAINT cotizaciones_resultado_encuesta_check
      CHECK (resultado_encuesta IS NULL OR resultado_encuesta BETWEEN 1 AND 5);
  END IF;
END $$;

-- Vista: reporte de cotizaciones (misma definición que 003_corregir_vistas.sql)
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

COMMIT;
