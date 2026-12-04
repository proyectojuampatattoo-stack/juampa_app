import re

import requests

from app.core.database import get_db_connection
from app.core.config import settings

EMAIL_REGEX = r"[^@\s]+@[^@\s]+\.[^@\s]+"
ROL_VALIDOS = ("dueno", "tatuador")
MIN_CLAVE_LONGITUD = 8


def _validar_correo(correo: str) -> None:
    if not re.fullmatch(EMAIL_REGEX, correo):
        raise ValueError("Correo inválido")


def _validar_nombre(nombre: str) -> None:
    if not (1 <= len(nombre) <= 50):
        raise ValueError("Nombre debe tener entre 1 y 50 caracteres")


def _validar_rol(rol: str) -> None:
    if rol not in ROL_VALIDOS:
        raise ValueError(f"Rol inválido. Debe ser uno de: {', '.join(ROL_VALIDOS)}")


def _validar_clave(clave: str) -> None:
    if len(clave) < MIN_CLAVE_LONGITUD:
        raise ValueError(f"Clave debe tener al menos {MIN_CLAVE_LONGITUD} caracteres")


def _es_dueno(user) -> bool:
    return user.get("rol") == "dueno"


def _propio_registro(user, id_usuario: str) -> bool:
    return _es_dueno(user) and user.get("id_usuario") == id_usuario


def listar_usuarios(db, user) -> list:
    """Lista todos los usuarios. Solo dueño puede ver todos."""
    if not _es_dueno(user):
        raise ValueError("Solo el dueño puede listar todos los usuarios.")

    with db.cursor() as cur:
        cur.execute(
            "SELECT id_usuario, nombre, correo, rol, activo, created_at FROM public.usuarios ORDER BY nombre"
        )
        return cur.fetchall()



def listar_tatuadores_activos(db, user) -> list:
    """Lista los tatuadores y el dueño con cuenta activa.

    Solo el dueño puede llamar esta función.
    Retorna usuarios con activo=True y rol 'dueno' o 'tatuador', ordenados por nombre.

    Args:
        db: Conexión a base de datos.
        user: Diccionario con información del usuario actual.

    Returns:
        Lista de diccionarios con id_usuario, nombre, rol.

    Raises:
        ValueError: Si el usuario no es dueño.
    """
    if not _es_dueno(user):
        raise ValueError("Solo el dueño puede listar tatuadores activos.")

    with db.cursor() as cur:
        cur.execute(
            """
            SELECT id_usuario, nombre, rol
            FROM public.usuarios
            WHERE activo = true AND rol IN ('dueno', 'tatuador')
            ORDER BY nombre ASC
            """
        )
        usuarios = cur.fetchall()

    return [
        {"id_usuario": u["id_usuario"], "nombre": u["nombre"], "rol": u["rol"]}
        for u in usuarios
]






def crear_usuario(db, user, nombre: str, correo: str, rol: str, clave: str) -> dict:
    """Crear usuario en Auth y en public.usuarios. Solo dueño."""
    if not _es_dueno(user):
        raise ValueError("Solo el dueño puede crear usuarios.")

    _validar_correo(correo)
    _validar_nombre(nombre)
    _validar_rol(rol)
    _validar_clave(clave)

    headers = {
        "apikey": settings.SUPABASE_ANON_KEY,
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
        "Content-Type": "application/json",
    }

    # 1. Crear usuario en Supabase Auth via Admin API
    resp = requests.post(
        f"{settings.SUPABASE_URL}/auth/v1/admin/users",
        headers=headers,
        json={"email": correo, "password": clave, "email_confirm": True},
        timeout=10,
    )

    if resp.status_code not in (200, 201):
        detalle = ""
        try:
            body = resp.json()
        except ValueError:
            body = None

        if isinstance(body, dict):
            for campo in ("msg", "error_description", "message", "error"):
                valor = body.get(campo)
                if valor:
                    detalle = str(valor).strip()
                    if detalle:
                        break

        if not detalle:
            detalle = (resp.text or "").strip()[:300] or "Respuesta sin detalle"

        raise ValueError(
            f"No se pudo crear el usuario en Auth ({resp.status_code}): {detalle}"
        )

    auth_data = resp.json()
    id_usuario = auth_data["id"]

    # 2. Insertar fila en public.usuarios
    with db.cursor() as cur:
        cur.execute(
            """
            INSERT INTO public.usuarios (id_usuario, nombre, correo, rol, activo)
            VALUES (%s, %s, %s, %s, true)
            """,
            (id_usuario, nombre, correo, rol),
        )

    db.commit()
    return {"id_usuario": id_usuario, "nombre": nombre, "correo": correo, "rol": rol, "activo": True}


def editar_usuario(db, user, id_usuario: str, nombre: str, rol: str, activo: bool) -> dict:
    """Editar usuario. Solo dueño. No puede quitarse el rol de dueño ni desactivarse a sí mismo."""
    if not _es_dueno(user):
        raise ValueError("Solo el dueño puede editar usuarios.")

    _validar_nombre(nombre)
    _validar_rol(rol)

    with db.cursor() as cur:
        cur.execute(
            "SELECT id_usuario, nombre, rol, activo FROM public.usuarios WHERE id_usuario = %s",
            (id_usuario,),
        )
        target = cur.fetchone()
        if not target:
            raise ValueError("Usuario no encontrado")

        # Verificar restricciones para propio registro
        if _propio_registro(user, id_usuario):
            # No se permite cambiar el rol away de 'dueno'
            if rol != "dueno":
                raise ValueError("No se puede modificar tu propio rol de dueño")
            # No se permite desactivar su propia cuenta
            if activo is False:
                raise ValueError("No se puede desactivar tu propia cuenta")

        updates = []
        params = []

        if nombre is not None and nombre != target["nombre"]:
            updates.append("nombre = %s")
            params.append(nombre)
        if rol != target["rol"]:
            updates.append("rol = %s")
            params.append(rol)
        if activo is not None and activo != target["activo"]:
            updates.append("activo = %s")
            params.append(activo)

        if not updates:
            raise ValueError("Nada que actualizar")

        params.append(id_usuario)
        query = f"UPDATE public.usuarios SET {', '.join(updates)} WHERE id_usuario = %s RETURNING id_usuario, nombre, correo, rol, activo"

        cur.execute(query, params)
        updated = cur.fetchone()

    db.commit()
    return {"id_usuario": updated["id_usuario"], "nombre": updated["nombre"], "correo": updated["correo"], "rol": updated["rol"], "activo": updated["activo"]}


def cambiar_clave(db, user, id_usuario: str, nueva_clave: str) -> dict:
    """Cambiar clave de un usuario via Admin API. Solo dueño."""
    if not _es_dueno(user):
        raise ValueError("Solo el dueño puede cambiar claves.")

    _validar_clave(nueva_clave)

    headers = {
        "apikey": settings.SUPABASE_ANON_KEY,
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
        "Content-Type": "application/json",
    }

    resp = requests.put(
        f"{settings.SUPABASE_URL}/auth/v1/admin/users/{id_usuario}",
        headers=headers,
        json={"password": nueva_clave},
        timeout=10,
    )

    if resp.status_code != 200:
        raise ValueError("No se pudo cambiar la clave")

    return {"id_usuario": id_usuario, "clave_cambiada": True}


def crear_solicitud_clave(db, correo: str) -> dict:
    """Crear solicitud de clave. Sin sesión.
    Si el correo existe en usuarios y activo, inserta 'Pendiente' (no duplicar).
    Siempre devuelve lo mismo exista o no el correo, para no revelar estatus.
    """
    _validar_correo(correo)

    with db.cursor() as cur:
        cur.execute(
            """
            INSERT INTO public.solicitudes_clave (correo, estado)
            SELECT %s, 'Pendiente'
            WHERE EXISTS (
                SELECT 1 FROM public.usuarios WHERE correo = %s AND activo = true
            )
            AND NOT EXISTS (
                SELECT 1 FROM public.solicitudes_clave WHERE correo = %s AND estado = 'Pendiente'
            )
            """,
            (correo, correo, correo),
        )
        db.commit()

    return {"correo": correo, "estado": "Pendiente", "creada": True}


def listar_solicitudes(db, user) -> list:
    """Listar solicitudes de clave. Solo dueño."""
    if not _es_dueno(user):
        raise ValueError("Solo el dueño puede listar solicitudes.")

    with db.cursor() as cur:
        cur.execute(
            "SELECT id_solicitud, correo, estado, created_at FROM public.solicitudes_clave ORDER BY created_at DESC"
        )
        return cur.fetchall()


def resolver_solicitud(db, user, id_solicitud: str) -> dict:
    """Resolver una solicitud de clave. Solo dueño. Marca como Resuelta y setea fecha_resuelta."""
    if not _es_dueno(user):
        raise ValueError("Solo el dueño puede resolver solicitudes.")

    with db.cursor() as cur:
        cur.execute(
            """
            UPDATE public.solicitudes_clave
            SET estado = 'Resuelta', fecha_resuelta = CURRENT_TIMESTAMP
            WHERE id_solicitud = %s
            RETURNING id_solicitud, correo, estado, fecha_resuelta
            """,
            (id_solicitud,),
        )
        result = cur.fetchone()

        if not result:
            raise ValueError("Solicitud no encontrada")

    db.commit()
    return {"id_solicitud": result["id_solicitud"], "correo": result["correo"], "estado": result["estado"], "fecha_resuelta": result["fecha_resuelta"]}