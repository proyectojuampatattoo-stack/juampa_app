from datetime import date, time, timedelta
from unittest.mock import MagicMock, patch

import pytest

from app.services import importacion_planilla as servicio


def crear_fila(**cambios):
    fecha_cita = date.today() + timedelta(days=1)
    while fecha_cita.weekday() > 4:
        fecha_cita += timedelta(days=1)
    fila = {
        "telefono": 56912345678,
        "nombre": "Ana",
        "apellido": "Pérez",
        "correo": "ana@example.com",
        "sexo": "Mujer",
        "edad": 28,
        "instagram": "@ana",
        "ciudad": "Coquimbo",
        "medio_contacto": "WhatsApp",
        "estilo": "Tradicional",
        "categoria": "Color",
        "zona_cuerpo": "Brazo",
        "tamano": "Mediano (5-15cm)",
        "tatuador": "Tatuadora",
        "monto_cotizado": 50000,
        "estado_caja": "Abonado/confirmado",
        "monto_abono": 20000,
        "fecha_cita": fecha_cita,
        "hora_bloque": time(10),
        "fecha_cita_reagendada": None,
        "hora_bloque_reagendada": None,
        "motivo": None,
        "fecha_cotizacion": date.today(),
        "observaciones": None,
        "resultado_encuesta": None,
    }
    fila.update(cambios)
    return fila


def test_parsear_fila_rechaza_abono_positivo_menor_al_minimo():
    fila = crear_fila(monto_abono=19999)

    with pytest.raises(ValueError, match="menor a \\$20.000"):
        servicio._parsear_fila(fila, 2)


def test_parsear_fila_rechaza_edad_menor_de_18():
    fila = crear_fila(edad=17)

    with pytest.raises(ValueError, match="menor de 18 años"):
        servicio._parsear_fila(fila, 2)


def test_parsear_fila_acepta_edad_18():
    fila = crear_fila(edad=18)

    datos = servicio._parsear_fila(fila, 2)
    assert datos["edad"] == 18


@pytest.mark.parametrize(
    ("valor", "esperada"),
    [(10.0, time(10)), (13.0, time(13)), (10 / 24, time(10)), (13 / 24, time(13))],
)
def test_convertir_hora_acepta_horas_excel_numericas(valor, esperada):
    assert servicio._convertir_hora(valor, "hora_bloque") == esperada


def test_eventos_reagendada_libera_bloque_anterior_y_conserva_historial():
    fila_base = crear_fila()
    datos = crear_fila(
        fecha_cita=fila_base["fecha_cita"],
        fecha_cita_reagendada=fila_base["fecha_cita"] + timedelta(days=7),
        hora_bloque_reagendada=time(13),
        motivo="Reprogramación por cliente",
    )
    datos = servicio._parsear_fila(datos, 2)

    eventos = servicio._eventos_cita(datos, "usuario-1", 1)

    assert [evento["estado"] for evento in eventos] == ["Cancelada", "Reagendada"]
    assert [evento["fecha"] for evento in eventos] == [
        fila_base["fecha_cita"],
        fila_base["fecha_cita"] + timedelta(days=7),
    ]
    assert all(evento["id_motivo"] == 1 for evento in eventos)


def test_previsualizar_solo_lee_y_cierra_la_conexion():
    conn, cur = MagicMock(), MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    with patch.object(
        servicio,
        "_analizar_planilla",
        return_value=(
            {"id_usuario": "user-1", "rol": "dueno"},
            [servicio._resultado_fila(2, "fila-1", "lista", "Lista para importar.")],
        ),
    ):
        with patch.object(servicio, "get_db_connection", return_value=conn):
            resultado = servicio.previsualizar_planilla(b"excel", "user-1")

    assert resultado["listos"] == 1
    conn.commit.assert_not_called()
    conn.rollback.assert_called_once()
    conn.close.assert_called_once()


def test_insertar_fila_usa_savepoint_y_guarda_huella():
    _, cur = MagicMock(), MagicMock()
    cur.fetchone.side_effect = [
        {"id_cliente": "cliente-1"},
        {"id_tatuaje": "tatuaje-1"},
        {"id_cotizacion": "cotizacion-1"},
    ]
    datos = servicio._parsear_fila(crear_fila(), 2)
    datos.update(
        id_tatuador="tatuador-1",
        id_motivo=None,
        eventos_cita=[
            {
                "fecha": datos["fecha_cita"],
                "hora": datos["hora_bloque"],
                "estado": "Agendada",
                "id_motivo": None,
                "id_tatuador": "tatuador-1",
            }
        ],
    )
    resultado = servicio._resultado_fila(
        2, "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", "lista", "Lista para importar.", datos
    )
    resultado["huella"] = "a" * 64

    servicio._insertar_fila(cur, resultado, "usuario-1")

    sql = [llamada.args[0] for llamada in cur.execute.call_args_list]
    assert sql[0] == "SAVEPOINT importar_planilla_fila"
    assert any("INSERT INTO public.pagos" in consulta for consulta in sql)
    assert any("INSERT INTO public.citas" in consulta for consulta in sql)
    registro = next(i for i, consulta in enumerate(sql) if "INSERT INTO public.importacion_filas" in consulta)
    assert cur.execute.call_args_list[registro].args[1][1] == "a" * 64
    assert sql[-1] == "RELEASE SAVEPOINT importar_planilla_fila"
