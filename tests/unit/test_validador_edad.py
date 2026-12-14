from datetime import date

from app.validators.edad import calcular_edad, validar_mayoria_edad

HOY = date(2026, 12, 13)


def test_17_anos_sin_autorizacion_leva_valueerror():
    fecha = date(HOY.year - 17, HOY.month, HOY.day)
    try:
        validar_mayoria_edad(fecha, False, hoy=HOY)
    except ValueError as e:
        assert "18 años" in str(e)
    else:
        raise AssertionError("Se esperaba ValueError")


def test_17_anos_con_autorizacion_es_valido():
    fecha = date(HOY.year - 17, HOY.month, HOY.day)
    validar_mayoria_edad(fecha, True, hoy=HOY)


def test_exactamente_18_hoy_es_valido():
    fecha = date(HOY.year - 18, HOY.month, HOY.day)
    validar_mayoria_edad(fecha, False, hoy=HOY)


def test_fecha_futura_leva_valueerror():
    fecha = date(HOY.year + 1, 1, 1)
    try:
        validar_mayoria_edad(fecha, False, hoy=HOY)
    except ValueError:
        pass
    else:
        raise AssertionError("Se esperaba ValueError")


def test_calcular_edad_dia_antes_del_cumpleanos():
    fecha = date(HOY.year - 20, HOY.month, HOY.day + 1)
    assert calcular_edad(fecha, HOY) == 19


def test_calcular_edad_dia_del_cumpleanos():
    fecha = date(HOY.year - 20, HOY.month, HOY.day)
    assert calcular_edad(fecha, HOY) == 20
