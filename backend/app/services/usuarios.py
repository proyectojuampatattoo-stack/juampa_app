from app.core.database import get_db_connection


def listar_usuarios(db, user):
    """Lista todos los usuarios. Solo dueño puede ver todos."""
    user_rol = user.get("rol")
    if user_rol != "dueno":
        raise ValueError("Solo el dueño puede listar todos los usuarios.")

    with db.cursor() as cur:
        cur.execute(
            """
            SELECT id_usuario, nombre, correo, rol, activo, created_at
            FROM public.usuarios
            ORDER BY nombre
            """
        )
        return cur.fetchall()


def listar_tatuadores_activos(db, user):
    """Lista tatuadores con rol 'tatuador' y activo = true."""
    user_rol = user.get("rol")
    if user_rol != "dueno":
        raise ValueError("Solo el dueño puede listar tatuadores activos.")

    with db.cursor() as cur:
        cur.execute(
            """
            SELECT id_usuario, nombre, correo, activo, created_at
            FROM public.usuarios
            WHERE rol = 'tatuador' AND activo = true
            ORDER BY nombre
            """
        )
        return cur.fetchall()


def activar_desactivar(db, id_usuario, user):
    """Activa o desactiva un usuario (toggle del campo activo). Solo dueño.

    Args:
        id_usuario: UUID del usuario a activar/desactivar.
        user: dict con rol e id_usuario del solicitante.
    """
    user_rol = user.get("rol")
    if user_rol != "dueno":
        raise ValueError("Solo el dueño puede activar o desactivar usuarios.")

    with db.cursor() as cur:
        # Verificar que el usuario exista y no sea el propio dueño
        cur.execute(
            """
            SELECT nombre, rol, activo FROM public.usuarios
            WHERE id_usuario = %s
            """,
            (id_usuario,),
        )
        target = cur.fetchone()
        if not target:
            raise ValueError(f"Usuario {id_usuario} no encontrado.")

        if target["rol"] == "dueno":
            raise ValueError("No se puede desactivar a un usuario con rol dueño.")

        nuevo_estado = not target["activo"]
        cur.execute(
            """
            UPDATE public.usuarios
            SET activo = %s
            WHERE id_usuario = %s
            RETURNING id_usuario, nombre, activo
            """,
            (nuevo_estado, id_usuario),
        )
        updated = cur.fetchone()
        db.commit()
        return {
            "id_usuario": updated["id_usuario"],
            "nombre": updated["nombre"],
            "activo": updated["activo"],
        }
