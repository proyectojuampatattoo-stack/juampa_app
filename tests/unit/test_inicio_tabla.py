import vistas.inicio as inicio


def test_proximas_sesiones_uses_shared_table_with_existing_data(monkeypatch):
    rendered = {}

    def capture_table(rows, key):
        rendered["rows"] = rows
        rendered["key"] = key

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
    assert list(rendered["rows"][0]) == [
        "Fecha",
        "Hora",
        "Cliente / sesión",
        "Responsable",
        "Estado de la cita",
    ]
    assert rendered["rows"][0]["Hora"] == "10:00"
    assert rendered["rows"][0]["Cliente / sesión"] == "Ana Rojas"
    assert rendered["rows"][0]["Responsable"] == "Marta"
    assert rendered["rows"][0]["Estado de la cita"] == "Agendada"
