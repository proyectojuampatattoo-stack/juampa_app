BEGIN;

-- Detectar duplicados antes de normalizar.
-- Si dos clientes distintos terminarían con el mismo teléfono normalizado,
-- no se aplica ninguna actualización. Resolver manualmente los conflictos
-- (editar uno de los clientes para que tenga un teléfono distinto) y volver
-- a ejecutar la migración.
DO $$
DECLARE
    dup_count integer;
BEGIN
    WITH normalizados AS (
        SELECT id_cliente,
               telefono,
               CASE
                 WHEN length(regexp_replace(telefono, '\D', '', 'g')) = 9
                      AND regexp_replace(telefono, '\D', '', 'g') LIKE '9%'
                 THEN '+56' || regexp_replace(telefono, '\D', '', 'g')
                 WHEN length(regexp_replace(telefono, '\D', '', 'g')) = 11
                      AND regexp_replace(telefono, '\D', '', 'g') LIKE '569%'
                 THEN '+' || regexp_replace(telefono, '\D', '', 'g')
                 ELSE
                   CASE
                     WHEN telefono LIKE '+%' THEN '+' || regexp_replace(telefono, '\D', '', 'g')
                     ELSE regexp_replace(telefono, '\D', '', 'g')
                   END
                END AS telefono_norm
        FROM public.clientes
        WHERE telefono IS NOT NULL
    )
    SELECT COUNT(*) INTO dup_count
    FROM normalizados n1
    JOIN normalizados n2
      ON n1.telefono_norm = n2.telefono_norm
     AND n1.id_cliente <> n2.id_cliente;

    IF dup_count > 0 THEN
        RAISE EXCEPTION
            'Se detectaron teléfonos duplicados tras la normalización (%. duplicados). '
            'Resuelva los conflictos manualmente antes de ejecutar la migración.',
            dup_count;
    END IF;
END
$$;

-- Normalizar teléfonos existentes al formato canónico:
-- 9 dígitos que empiezan con 9 -> "+56" + dígitos
-- 11 dígitos que empiezan con 569 -> "+" + dígitos
-- otro caso -> solo dígitos
UPDATE public.clientes
SET telefono = CASE
  WHEN length(regexp_replace(telefono, '\D', '', 'g')) = 9
       AND regexp_replace(telefono, '\D', '', 'g') LIKE '9%'
  THEN '+56' || regexp_replace(telefono, '\D', '', 'g')
  WHEN length(regexp_replace(telefono, '\D', '', 'g')) = 11
       AND regexp_replace(telefono, '\D', '', 'g') LIKE '569%'
  THEN '+' || regexp_replace(telefono, '\D', '', 'g')
   ELSE
     CASE
       WHEN telefono LIKE '+%' THEN '+' || regexp_replace(telefono, '\D', '', 'g')
       ELSE regexp_replace(telefono, '\D', '', 'g')
     END
 END
WHERE telefono IS NOT NULL;

COMMIT;
