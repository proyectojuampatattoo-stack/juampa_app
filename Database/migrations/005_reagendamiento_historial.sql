BEGIN;

ALTER TABLE public.citas
  ADD COLUMN IF NOT EXISTS es_reagendamiento boolean NOT NULL DEFAULT false;

UPDATE public.citas
SET es_reagendamiento = true
WHERE estado_cita = 'Reagendada';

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

      SELECT COALESCE(SUM(monto), 0) / 20000 INTO total_abonos
      FROM public.pagos
      WHERE id_cotizacion = NEW.id_cotizacion
        AND tipo_pago IN ('Abono', 'Nuevo Abono');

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

COMMIT;