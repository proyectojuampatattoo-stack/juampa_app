ESTADOS_CITA_ACTIVA = frozenset({"Agendada", "Reagendada"})


def filtrar_citas_activas(citas):
    return [
        cita
        for cita in (citas or [])
        if cita.get("estado_cita") in ESTADOS_CITA_ACTIVA
    ]



from datetime import date

from app.validators.agenda import motivo_bloque_no_agendable
from utils.formato import ahora_chile


def filtrar_bloques_agendables(fecha, bloques, ahora=None):
    """Deja solo los bloques que aún se pueden reservar."""
    fecha = fecha if isinstance(fecha, date) else date.fromisoformat(str(fecha)[:10])
    ahora = ahora or ahora_chile()
    return [b for b in bloques if motivo_bloque_no_agendable(fecha, b, ahora) is None]