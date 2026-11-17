BEGIN;

DROP INDEX IF EXISTS public.unique_fecha_bloque_tatuador_activo;
DROP INDEX IF EXISTS public.ux_citas_fecha_bloque_activa;

CREATE INDEX IF NOT EXISTS idx_citas_fecha
  ON public.citas (fecha_cita);

CREATE INDEX IF NOT EXISTS idx_citas_tatuador
  ON public.citas (id_tatuador);

CREATE INDEX IF NOT EXISTS idx_citas_fecha_bloque
  ON public.citas (fecha_cita, hora_bloque);

CREATE UNIQUE INDEX IF NOT EXISTS idx_citas_agenda_unica_activa
  ON public.citas (
      fecha_cita,
      hora_bloque,
      id_tatuador
  )
  WHERE estado_cita IN ('Agendada', 'Reagendada');

COMMIT;
