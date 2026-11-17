ESTADOS_CITA_ACTIVA = frozenset({"Agendada", "Reagendada"})


def filtrar_citas_activas(citas):
    return [
        cita
        for cita in (citas or [])
        if cita.get("estado_cita") in ESTADOS_CITA_ACTIVA
    ]
