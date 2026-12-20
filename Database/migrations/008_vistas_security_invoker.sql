BEGIN;

ALTER VIEW public.vw_dashboard_kpis SET (security_invoker = true);
ALTER VIEW public.vw_historial_pagos SET (security_invoker = true);
ALTER VIEW public.vw_importes_por_estilo SET (security_invoker = true);
ALTER VIEW IF EXISTS public.vw_looker_reactivaciones SET (security_invoker = true);
ALTER VIEW public.vw_reporte_cotizaciones SET (security_invoker = true);

COMMIT;