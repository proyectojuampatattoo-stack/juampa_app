BEGIN;

DROP VIEW IF EXISTS public.vw_dashboard_kpis;
DROP VIEW IF EXISTS public.vw_ds_cotizaciones;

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

ALTER VIEW public.vw_ds_cotizaciones SET (security_invoker = true);
ALTER VIEW public.vw_dashboard_kpis SET (security_invoker = true);
REVOKE ALL ON public.vw_ds_cotizaciones, public.vw_dashboard_kpis FROM anon, authenticated;

COMMIT;
