BEGIN;

CREATE TABLE IF NOT EXISTS public.solicitudes_clave (
  id_solicitud uuid NOT NULL DEFAULT gen_random_uuid() PRIMARY KEY,
  correo varchar NOT NULL,
  estado varchar NOT NULL DEFAULT 'Pendiente' CHECK (estado IN ('Pendiente','Resuelta')),
  created_at timestamptz DEFAULT CURRENT_TIMESTAMP,
  fecha_resuelta timestamptz,
  id_usuario_resuelve uuid REFERENCES public.usuarios(id_usuario)
);

ALTER TABLE public.solicitudes_clave ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_policies
    WHERE schemaname = 'public'
      AND tablename = 'solicitudes_clave'
      AND policyname = 'pol_solicitudes_clave_dueno_todo'
  ) THEN
    CREATE POLICY pol_solicitudes_clave_dueno_todo ON public.solicitudes_clave
      FOR ALL TO authenticated
      USING (
        EXISTS (
          SELECT 1 FROM public.usuarios u2
          WHERE u2.id_usuario = auth.uid() AND u2.rol = 'dueno'
        )
      )
      WITH CHECK (
        EXISTS (
          SELECT 1 FROM public.usuarios u2
          WHERE u2.id_usuario = auth.uid() AND u2.rol = 'dueno'
        )
      );
  END IF;
END
$$;

CREATE UNIQUE INDEX IF NOT EXISTS idx_solicitudes_clave_correo_pendiente
  ON public.solicitudes_clave (lower(correo))
  WHERE estado = 'Pendiente';

COMMIT;