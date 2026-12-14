from datetime import date, datetime, timezone
import re
from zoneinfo import ZoneInfo

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]

TELEFONO_RE = re.compile(r"^\+?[0-9]{8,15}$")
CORREO_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MONTO_COTIZADO_MINIMO = 20000
INCREMENTO_MONTO_COTIZADO = 5000


def telefono_valido(telefono):
    """Valida el formato definido en el diccionario de datos y la base."""
    return bool(TELEFONO_RE.fullmatch(str(telefono or "").strip()))


def correo_valido(correo):
    """Valida el formato definido en el diccionario de datos y la base."""
    return bool(CORREO_RE.fullmatch(str(correo or "").strip()))


def monto_cotizado_valido(monto):
    """Valida el mínimo y los incrementos permitidos para una cotización."""
    return (
        isinstance(monto, int)
        and not isinstance(monto, bool)
        and monto >= MONTO_COTIZADO_MINIMO
        and (monto - MONTO_COTIZADO_MINIMO) % INCREMENTO_MONTO_COTIZADO == 0
    )


def clp(valor):
    """1340000 -> $1.340.000"""
    return "$" + f"{int(round(float(valor or 0))):,}".replace(",", ".")


def pct(valor):
    """0.667 -> 66,7%"""
    return f"{float(valor or 0) * 100:.1f}".replace(".", ",") + "%"


def hoy_chile():
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/Santiago")).date()
    except Exception:
        return date.today()


def fecha_larga(valor):
    """'2026-10-26' -> 'Lunes 26 de octubre'"""
    d = date.fromisoformat(str(valor)[:10])
    return f"{DIAS[d.weekday()].capitalize()} {d.day} de {MESES[d.month - 1]}"


def hora_corta(valor):
    """'13:00:00' -> '13:00'"""
    return str(valor)[:5]


def a_hora_chile(valor):
    if valor is None or valor == "":
        return "—"
    try:
        fecha = valor if isinstance(valor, datetime) else datetime.fromisoformat(str(valor))
        if fecha.tzinfo is None:
            fecha = fecha.replace(tzinfo=timezone.utc)
        return fecha.astimezone(ZoneInfo("America/Santiago")).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(valor)[:16]


def ahora_chile():
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/Santiago"))
    except Exception:
        return datetime.now()        