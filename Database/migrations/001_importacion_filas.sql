CREATE TABLE IF NOT EXISTS public.importacion_filas (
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

ALTER TABLE public.importacion_filas ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_policies
    WHERE schemaname = 'public'
      AND tablename = 'importacion_filas'
      AND policyname = 'pol_importacion_filas_dueno_todo'
  ) THEN
    CREATE POLICY pol_importacion_filas_dueno_todo ON public.importacion_filas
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

  IF NOT EXISTS (
    SELECT 1 FROM pg_policies
    WHERE schemaname = 'public'
      AND tablename = 'importacion_filas'
      AND policyname = 'pol_importacion_filas_tatuador_propio'
  ) THEN
    CREATE POLICY pol_importacion_filas_tatuador_propio ON public.importacion_filas
      FOR ALL TO authenticated
      USING (id_usuario_importa = auth.uid())
      WITH CHECK (id_usuario_importa = auth.uid());
  END IF;
END
$$;
