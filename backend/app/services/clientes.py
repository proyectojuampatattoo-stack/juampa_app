from datetime import date

from app.core.database import get_db_connection
from app.validators.edad import calcular_edad, validar_mayoria_edad


def obtener_clientes(db, user):
    """Devuelve clientes según el rol del usuario."""
    rol = user.get("rol")
    id_usuario = user.get("id_usuario")
    with db.cursor() as cur:
        if rol == "dueno":
            cur.execute(
                """
                SELECT id_cliente, nombre, apellido, telefono, correo,
                       instagram, sexo, edad, ciudad, medio_contacto,
                       fecha_nacimiento, autorizacion_tutor,
                       id_usuario_creador, created_at
                FROM public.clientes
                ORDER BY created_at DESC
                """
            )
        else:
            cur.execute(
                """
                SELECT DISTINCT c.id_cliente, c.nombre, c.apellido, c.telefono, c.correo,
                       c.instagram, c.sexo, c.edad, c.ciudad, c.medio_contacto,
                       c.fecha_nacimiento, c.autorizacion_tutor,
                       c.id_usuario_creador, c.created_at
                FROM public.clientes c
                WHERE c.id_usuario_creador = %s
                   OR EXISTS (
                       SELECT 1 FROM public.cotizaciones cot
                       WHERE cot.id_cliente = c.id_cliente
                         AND cot.id_tatuador = %s
                   )
                ORDER BY c.created_at DESC
                """,
                (id_usuario, id_usuario),
            )
        return cur.fetchall()


def crear_cliente(db, datos, id_usuario):
    with db.cursor() as cur:
        cur.execute(
            """
            INSERT INTO public.clientes
                (nombre, apellido, telefono, correo, instagram,
                 sexo, edad, ciudad, medio_contacto, id_usuario_creador)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id_cliente
            """,
            (
                datos.nombre, datos.apellido, datos.telefono, datos.correo,
                datos.instagram, datos.sexo, datos.edad, datos.ciudad,
                datos.medio_contacto, id_usuario,
            ),
        )
        row = cur.fetchone()
        db.commit()
        return {"id_cliente": row["id_cliente"]}


def actualizar_cliente(db, id_cliente, datos, id_usuario):
    fecha_nacimiento = getattr(datos, "fecha_nacimiento", None)
    autorizacion_tutor = getattr(datos, "autorizacion_tutor", False)
    if isinstance(fecha_nacimiento, date):
        validar_mayoria_edad(fecha_nacimiento, autorizacion_tutor)
        edad = calcular_edad(fecha_nacimiento)
    else:
        edad = getattr(datos, "edad", None)
    with db.cursor() as cur:
        cur.execute(
            """
            UPDATE public.clientes
            SET nombre = COALESCE(%s, nombre),
                apellido = COALESCE(%s, apellido),
                telefono = COALESCE(%s, telefono),
                correo = COALESCE(%s, correo),
                instagram = COALESCE(%s, instagram),
                sexo = COALESCE(%s, sexo),
                edad = COALESCE(%s, edad),
                ciudad = COALESCE(%s, ciudad),
                medio_contacto = COALESCE(%s, medio_contacto),
                fecha_nacimiento = COALESCE(%s, fecha_nacimiento),
                autorizacion_tutor = COALESCE(%s, autorizacion_tutor)
            WHERE id_cliente = %s
            RETURNING id_cliente
            """,
            (
                datos.nombre, datos.apellido, datos.telefono, datos.correo,
                datos.instagram, datos.sexo, edad, datos.ciudad,
                datos.medio_contacto, fecha_nacimiento,
                autorizacion_tutor, id_cliente,
            ),
        )
        row = cur.fetchone()
        db.commit()
        return {"id_cliente": row["id_cliente"]}
