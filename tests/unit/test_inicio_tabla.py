import vistas.inicio as inicio


def test_proximas_sesiones_uses_shared_table_with_existing_data(monkeypatch):
    rendered = {}

    def capture_table(rows, key, class_name=None):
        rendered["rows"] = rows
        rendered["key"] = key
        rendered["class_name"] = class_name

    monkeypatch.setattr(inicio, "render_tabla_estilizada", capture_table)
    inicio._tabla_sesiones(
        [
            {
                "fecha_cita": "2026-05-04",
                "hora_bloque": "10:00",
                "cliente_nombre": "Ana",
                "cliente_apellido": "Rojas",
                "responsable_nombre": "Marta",
                "estado_cita": "Agendada",
            }
        ]
    )

    assert rendered["key"] == "tabla_proximas_sesiones"
    assert rendered["class_name"] == "tabla-sesiones-dashboard"
    assert list(rendered["rows"][0]) == [
        "Fecha",
        "Hora",
        "Cliente",
        "Responsable",
        "Estado",
    ]
    assert rendered["rows"][0]["Hora"] == "10:00"
    assert rendered["rows"][0]["Cliente"] == "Ana Rojas"
    assert rendered["rows"][0]["Responsable"] == "Marta"
    assert rendered["rows"][0]["Estado"] == "Agendada"
