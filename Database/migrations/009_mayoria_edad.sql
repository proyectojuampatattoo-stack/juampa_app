BEGIN;

ALTER TABLE public.clientes
  ADD COLUMN IF NOT EXISTS fecha_nacimiento date;

ALTER TABLE public.clientes
  ADD COLUMN IF NOT EXISTS autorizacion_tutor boolean NOT NULL DEFAULT false;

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

DROP TRIGGER IF EXISTS trg_validar_mayoria_edad ON public.clientes;
CREATE TRIGGER trg_validar_mayoria_edad
  BEFORE INSERT OR UPDATE OF fecha_nacimiento, autorizacion_tutor
  ON public.clientes
  FOR EACH ROW
  EXECUTE FUNCTION public.fn_validar_mayoria_edad();

COMMIT;
