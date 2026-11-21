BEGIN;

DROP VIEW IF EXISTS public.vw_dashboard_kpis;
DROP VIEW IF EXISTS public.vw_reporte_cotizaciones;
DROP VIEW IF EXISTS public.vw_importes_por_estilo;
DROP VIEW IF EXISTS public.vw_historial_pagos;

-- Vista: reporte de cotizaciones (subconsultas agregadas por separado para evitar multiplicar filas)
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

-- Vista: métricas del dashboard (KPIs)
CREATE VIEW public.vw_dashboard_kpis AS
WITH totales AS (
  SELECT
    COALESCE(SUM(monto_cotizado), 0) AS total_cotizado,
    COUNT(*) AS cotizaciones_total,
    COUNT(*) FILTER (WHERE estado_caja IN ('Abonado/confirmado', 'Finalizado')) AS cotizaciones_reservadas,
    COUNT(*) FILTER (
      WHERE estado_caja IN ('Solo cotizando', 'Abono pendiente')
        AND (CURRENT_DATE - created_at::date) > 3
    ) AS sin_abono_3_dias
  FROM public.cotizaciones
  WHERE estado_caja <> 'Cancelado'
),
pagos_validos AS (
  SELECT c.id_cotizacion, COALESCE(SUM(p.monto), 0) AS total_pagado
  FROM public.cotizaciones c
  LEFT JOIN public.pagos p ON p.id_cotizacion = c.id_cotizacion
  WHERE c.estado_caja <> 'Cancelado'
  GROUP BY c.id_cotizacion
),
resumen_pagos AS (
  SELECT COALESCE(SUM(total_pagado), 0) AS total_pagado FROM pagos_validos
),
reactivadas AS (
  SELECT COUNT(DISTINCT r.id_cotizacion) AS reactivadas
  FROM public.reactivaciones r
  WHERE r.tipo_mensaje = 'Reactivacion Cotizacion'
    AND EXISTS (
      SELECT 1 FROM public.pagos p
      WHERE p.id_cotizacion = r.id_cotizacion
    )
)
SELECT
  t.total_cotizado,
  rp.total_pagado,
  (t.total_cotizado - rp.total_pagado) AS cuentas_por_cobrar,
  CASE WHEN t.cotizaciones_total > 0 THEN t.cotizaciones_reservadas::numeric / t.cotizaciones_total ELSE 0 END AS tasa_reserva,
  t.cotizaciones_total,
  t.cotizaciones_reservadas,
  t.sin_abono_3_dias,
  rc.reactivadas,
  CASE WHEN t.sin_abono_3_dias > 0 THEN rc.reactivadas::numeric / t.sin_abono_3_dias ELSE 0 END AS tasa_reactivacion
FROM totales t
CROSS JOIN resumen_pagos rp
CROSS JOIN reactivadas rc;

-- Vista: importes por estilo (sin duplicación de filas por pagos)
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
GROUP BY t.estilo;

-- Vista: historial de pagos con saldo acumulado tras cada pago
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

-- Función: validar reagendamiento disponible (INSERT y UPDATE a 'Reagendada')
CREATE OR REPLACE FUNCTION public.fn_validar_reagendamiento_disponible()
RETURNS TRIGGER AS $$
DECLARE
  total_abonos numeric;
  total_reagendamientos integer;
BEGIN
  IF TG_OP IN ('INSERT', 'UPDATE') THEN
    IF NEW.estado_cita = 'Reagendada' THEN
      SELECT COALESCE(SUM(monto), 0) / 20000 INTO total_abonos
      FROM public.pagos
      WHERE id_cotizacion = NEW.id_cotizacion
        AND tipo_pago IN ('Abono', 'Nuevo Abono');

      SELECT COUNT(*) INTO total_reagendamientos
      FROM public.citas
      WHERE id_cotizacion = NEW.id_cotizacion
        AND estado_cita = 'Reagendada'
        AND id_cita <> NEW.id_cita;

      IF total_reagendamientos >= FLOOR(total_abonos) THEN
        RAISE EXCEPTION 'Este abono ya cubrió un reagendamiento. Se requiere un nuevo abono de $20.000.';
      END IF;
    END IF;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

COMMIT;
