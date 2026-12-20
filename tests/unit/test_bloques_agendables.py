from datetime import date, datetime

from app.validators.agenda import FERIADOS, motivo_bloque_no_agendable
from utils.agenda import filtrar_bloques_agendables
from vistas.agenda import _estado_bloque_png

AHORA = datetime(2026, 11, 15, 14, 0, 0)


def test_fecha_feriado_devuelve_feriado():
    assert motivo_bloque_no_agendable(date(2026, 12, 8), "10:00", AHORA) == "Feriado"


def test_dia_anterior_a_ahora_devuelve_pasado():
    assert motivo_bloque_no_agendable(date(2026, 11, 14), "10:00", AHORA) == "Pasado"


def test_mismo_dia_hora_ya_transcurrida_devuelve_pasado():
    assert motivo_bloque_no_agendable(date(2026, 11, 15), "10:00", AHORA) == "Pasado"


def test_dia_siguiente_no_feriado_devuelve_none():
    assert motivo_bloque_no_agendable(date(2026, 11, 16), "10:00", AHORA) is None


def test_feriado_2026_12_08_esta_en_set():
    assert date(2026, 12, 8) in FERIADOS


def test_filtrar_bloques_agendables_quita_pasados_y_conserva_futuros():
    bloques = ["10:00", "13:00", "16:00", "18:00"]
    resultado = filtrar_bloques_agendables(date(2026, 11, 15), bloques, ahora=AHORA)
    assert resultado == ["16:00", "18:00"]


def test_estado_bloque_png_pasado_no_es_libre():
    etiqueta, color = _estado_bloque_png("Pasado", False)
    assert etiqueta != "LIBRE"
    assert etiqueta == "NO DISP."
    assert color == "#475569"


def test_estado_bloque_png_pasado_incluso_reservado_no_es_reservado():
    etiqueta, color = _estado_bloque_png("Pasado", True)
    assert etiqueta == "NO DISP."
    assert color == "#475569"


def test_estado_bloque_png_feriado_sigue_feriado():
    etiqueta, color = _estado_bloque_png("Feriado", False)
    assert etiqueta == "FERIADO"
    assert color == "#7C3AED"


def test_estado_bloque_png_libre_disponible():
    etiqueta, color = _estado_bloque_png(None, False)
    assert etiqueta == "LIBRE"
    assert color == "#10b981"


def test_estado_bloque_png_reservado():
    etiqueta, color = _estado_bloque_png(None, True)
    assert etiqueta == "RESERVADO"
    assert color == "#FF2E54"
