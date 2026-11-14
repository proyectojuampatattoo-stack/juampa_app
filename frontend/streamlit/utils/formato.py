from datetime import date, datetime

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]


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