import re


_TELEFONO_RE = re.compile(r"^\+?[0-9]{8,15}$")
_CORREO_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalizar_telefono(telefono):
    """Devuelve el teléfono en formato canónico.

    - 9 dígitos que empiezan con 9 -> "+56" + dígitos
    - 11 dígitos que empiezan con 569 -> "+" + dígitos
    - otro caso: solo dígitos y "+" inicial si lo traía.
    """
    raw = str(telefono or "")
    tiene_mas = raw.lstrip().startswith("+")
    digitos = "".join(c for c in raw if c.isdigit())
    if len(digitos) == 9 and digitos.startswith("9"):
        return "+56" + digitos
    if len(digitos) == 11 and digitos.startswith("569"):
        return "+" + digitos
    return ("+" if tiene_mas else "") + digitos


def validar_cliente(nombre, apellido, telefono, correo, instagram=None, edad=None) -> list[str]:
    errores = []

    nombre_limpio = str(nombre or "").strip()
    if not 1 <= len(nombre_limpio) <= 50:
        errores.append("Nombre obligatorio. Ingresa entre 1 y 50 caracteres.")

    apellido_limpio = str(apellido or "").strip()
    if not 1 <= len(apellido_limpio) <= 50:
        errores.append("Apellido obligatorio. Ingresa entre 1 y 50 caracteres.")

    telefono_normalizado = normalizar_telefono(telefono)
    if not _TELEFONO_RE.fullmatch(telefono_normalizado):
        errores.append("Teléfono inválido. Ingresa solo números, ej: +56912345678")

    if not _CORREO_RE.fullmatch(str(correo or "")):
        errores.append("Correo inválido. Ejemplo: usuario@dominio.cl")

    instagram_limpio = str(instagram).strip() if instagram is not None else ""
    if instagram_limpio and any(caracter.isspace() for caracter in instagram_limpio):
        errores.append("El usuario de Instagram no puede contener espacios.")

    if edad is not None and (
        isinstance(edad, bool) or not isinstance(edad, int) or not 14 <= edad <= 100
    ):
        errores.append("La edad debe ser un número entero entre 14 y 100.")

    return errores