BEGIN;

DROP VIEW IF EXISTS public.vw_importes_por_estilo;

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

ALTER VIEW public.vw_importes_por_estilo SET (security_invoker = true);
REVOKE ALL ON public.vw_importes_por_estilo FROM anon, authenticated;

COMMIT;
