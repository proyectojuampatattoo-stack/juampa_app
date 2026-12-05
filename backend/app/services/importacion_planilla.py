from copy import copy
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
import math
import numbers
import re
import uuid

from openpyxl import load_workbook
import pandas as pd

from app.core.database import get_db_connection


COLUMNAS_ENTRADA = (
    "telefono",
    "nombre",
    "apellido",
    "correo",
    "sexo",
    "edad",
    "instagram",
    "ciudad",
    "medio_contacto",
    "estilo",
    "categoria",
    "zona_cuerpo",
    "tamano",
    "tatuador",
    "monto_cotizado",
    "estado_caja",
    "monto_abono",
    "fecha_cita",
    "hora_bloque",
    "fecha_cita_reagendada",
    "hora_bloque_reagendada",
    "motivo",
    "fecha_cotizacion",
    "observaciones",
    "resultado_encuesta",
)

COLUMNAS_REQUERIDAS = set(COLUMNAS_ENTRADA) | {"revision", "id_fila"}
ESTADOS_COTIZACION = {
    "Solo cotizando",
    "Abono pendiente",
    "Abonado/confirmado",
    "Cancelado",
    "Finalizado",
}
ESTILOS = {"Anime", "Tradicional", "Fineline", "Blackwork", "Realismo"}
ZONAS = {"Brazo", "Antebrazo", "Pierna", "Espalda", "Pecho", "Costillas"}
TAMANOS = {"Pequeño (<5cm)", "Mediano (5-15cm)", "Grande (>15cm)"}
HORAS = {time(10), time(13), time(16), time(18)}
ESTADOS_CITAS = {
    "Abonado/confirmado": "Agendada",
    "Finalizado": "Atendida",
}
PAGO_MINIMO = 20000


def _normalizar_valor_opcional(valor):
    if valor is None or type(valor).__name__ in {"NaTType", "NAType"}:
        return None
    if isinstance(valor, str):
        valor = valor.strip()
        return valor or None
    if isinstance(valor, Decimal):
        return None if valor.is_nan() else valor
    if isinstance(valor, numbers.Real):
        valor = float(valor)
        if math.isnan(valor):
            return None
        if valor.is_integer():
            return int(valor)
    return valor


def _hay_datos(fila):
    return any(
        _normalizar_valor_opcional(fila.get(columna)) is not None
        for columna in COLUMNAS_ENTRADA
    )


def _valor_canonico(valor):
    valor = _normalizar_valor_opcional(valor)
    if isinstance(valor, (datetime, date, time)):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return format(valor, "f")
    return valor


def _huella_fila(fila):
    contenido = {
        columna: _valor_canonico(fila.get(columna))
        for columna in COLUMNAS_ENTRADA
    }
    serializado = json.dumps(
        contenido,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(serializado.encode("utf-8")).hexdigest()


def _convertir_entero(valor, nombre):
    valor = _normalizar_valor_opcional(valor)
    if isinstance(valor, bool) or valor is None:
        raise ValueError(f"{nombre} debe ser un número entero.")
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{nombre} debe ser un número entero.") from None
    if not numero.is_finite() or numero != numero.to_integral_value():
        raise ValueError(f"{nombre} debe ser un número entero.")
    return int(numero)


def _convertir_fecha(valor, nombre):
    valor = _normalizar_valor_opcional(valor)
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str):
        try:
            return date.fromisoformat(valor)
        except ValueError:
            pass
    raise ValueError(f"{nombre} debe ser una fecha válida.")


def _convertir_hora(valor, nombre):
    valor = _normalizar_valor_opcional(valor)
    if isinstance(valor, datetime):
        valor = valor.time()
    if isinstance(valor, time):
        hora = valor.replace(second=0, microsecond=0)
    elif isinstance(valor, numbers.Real) and not isinstance(valor, bool):
        numero = float(valor)
        if numero in {10, 13, 16, 18}:
            hora = time(int(numero))
        elif 0 <= numero < 1:
            segundos = round(numero * 24 * 60 * 60)
            hora = (
                time(hour=segundos // 3600)
                if segundos < 24 * 60 * 60 and segundos % 3600 == 0
                else None
            )
        else:
            hora = None
    elif isinstance(valor, str):
        try:
            hora = time.fromisoformat(valor)
        except ValueError:
            hora = None
    else:
        hora = None
    if hora not in HORAS:
        raise ValueError(f"{nombre} debe ser uno de los bloques horarios permitidos.")
    return hora


def _convertir_monto(valor, nombre):
    valor = _normalizar_valor_opcional(valor)
    if valor is None:
        return Decimal(0)
    try:
        monto = Decimal(str(valor))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{nombre} debe ser un monto válido en CLP.") from None
    if not monto.is_finite() or monto != monto.to_integral_value():
        raise ValueError(f"{nombre} debe ser un monto entero en CLP.")
    return monto


def _leer_planilla(contenido):
    try:
        df = pd.read_excel(io.BytesIO(contenido), sheet_name="Sesiones")
    except ValueError as exc:
        if "Sesiones" in str(exc):
            raise ValueError("No se encontró la hoja 'Sesiones' en el archivo.") from exc
        raise ValueError(str(exc)) from exc
    except Exception as exc:
        raise ValueError(f"No se pudo leer el archivo Excel: {exc}") from exc

    faltantes = sorted(COLUMNAS_REQUERIDAS - set(df.columns))
    if faltantes:
        raise ValueError(
            "Faltan columnas requeridas en la hoja 'Sesiones': "
            + ", ".join(faltantes)
        )
    return df


def preparar_planilla(contenido):
    """Agrega IDs estables a filas con datos y devuelve un Excel descargable."""
    try:
        workbook = load_workbook(io.BytesIO(contenido))
    except Exception as exc:
        raise ValueError(f"No se pudo preparar el archivo Excel: {exc}") from exc
    if "Sesiones" not in workbook.sheetnames:
        raise ValueError("No se encontró la hoja 'Sesiones' en el archivo.")

    sheet = workbook["Sesiones"]
    header_row = None
    headers = {}
    for row_number in range(1, min(sheet.max_row, 20) + 1):
        values = {
            str(cell.value).strip(): cell.column
            for cell in sheet[row_number]
            if cell.value is not None
        }
        if {"telefono", "nombre", "revision"}.issubset(values):
            header_row = row_number
            headers = values
            break
    if header_row is None:
        raise ValueError("No se encontraron los encabezados originales de 'Sesiones'.")

    if not set(COLUMNAS_ENTRADA).issubset(headers):
        faltantes = sorted(set(COLUMNAS_ENTRADA) - set(headers))
        raise ValueError("Faltan encabezados de entrada: " + ", ".join(faltantes))

    ids_agregados = 0
    ids_invalidos = 0
    id_column = headers.get("id_fila")
    if id_column is None:
        id_column = sheet.max_column + 1
        sheet.cell(header_row, id_column, "id_fila")
        source_style = sheet.cell(header_row, id_column - 1)
        sheet.cell(header_row, id_column)._style = copy(source_style._style)
        sheet.cell(header_row, id_column).number_format = "@"
        sheet.column_dimensions[sheet.cell(header_row, id_column).column_letter].width = 38

    input_columns = [headers[name] for name in COLUMNAS_ENTRADA]
    for row_number in range(header_row + 1, sheet.max_row + 1):
        if not any(sheet.cell(row_number, column).value is not None for column in input_columns):
            continue

        id_cell = sheet.cell(row_number, id_column)
        id_value = _normalizar_valor_opcional(id_cell.value)
        if id_value is None:
            id_cell.value = str(uuid.uuid4())
            id_cell.number_format = "@"
            if id_column > 1:
                id_cell._style = copy(sheet.cell(row_number, id_column - 1)._style)
            ids_agregados += 1
            continue
        try:
            uuid.UUID(str(id_value))
        except (ValueError, AttributeError):
            ids_invalidos += 1

    if ids_invalidos:
        return {
            "contenido_preparado": None,
            "ids_agregados": ids_agregados,
            "ids_invalidos": ids_invalidos,
            "requiere_reupload": False,
        }
    if ids_agregados == 0:
        return {
            "contenido_preparado": contenido,
            "ids_agregados": 0,
            "ids_invalidos": 0,
            "requiere_reupload": False,
        }

    workbook.calculation.fullCalcOnLoad = True
    workbook.calculation.forceFullCalc = True
    workbook.calculation.calcMode = "auto"
    output = io.BytesIO()
    workbook.save(output)
    return {
        "contenido_preparado": output.getvalue(),
        "ids_agregados": ids_agregados,
        "ids_invalidos": 0,
        "requiere_reupload": True,
    }


def _obtener_usuario(cur, id_usuario):
    cur.execute(
        """
        SELECT id_usuario, nombre, rol, activo
        FROM public.usuarios
        WHERE id_usuario = %s
        """,
        (id_usuario,),
    )
    usuario = cur.fetchone()
    if not usuario or not usuario["activo"]:
        raise ValueError("El usuario no existe o está inactivo.")
    if usuario["rol"] not in {"dueno", "tatuador"}:
        raise ValueError("El rol del usuario no puede importar planillas.")
    return usuario


def _parsear_fila(fila, numero_fila):
    datos = {
        columna: _normalizar_valor_opcional(fila.get(columna))
        for columna in COLUMNAS_ENTRADA
    }

    for campo in ("nombre", "apellido", "telefono", "correo", "tatuador"):
        if not datos[campo]:
            raise ValueError(f"{campo} es obligatorio.")

    datos["nombre"] = str(datos["nombre"]).strip()
    datos["apellido"] = str(datos["apellido"]).strip()
    datos["correo"] = str(datos["correo"]).strip()
    datos["tatuador"] = str(datos["tatuador"]).strip()

    if len(datos["nombre"]) > 50 or len(datos["apellido"]) > 50:
        raise ValueError("Nombre y apellido no pueden superar 50 caracteres.")
    telefono = datos["telefono"]
    if isinstance(telefono, numbers.Integral):
        telefono = str(int(telefono))
    elif isinstance(telefono, numbers.Real) and float(telefono).is_integer():
        telefono = str(int(telefono))
    else:
        telefono = str(telefono).strip()
    if not re.fullmatch(r"\+?[0-9]{8,15}", telefono):
        raise ValueError("Teléfono inválido; debe contener entre 8 y 15 dígitos.")
    datos["telefono"] = telefono

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", datos["correo"]):
        raise ValueError("Correo inválido.")

    sexo = datos["sexo"]
    if sexo is not None and sexo not in {"Mujer", "Hombre", "No Especifica"}:
        raise ValueError("Sexo no permitido.")
    edad = datos["edad"]
    if edad is not None:
        edad = _convertir_entero(edad, "edad")
        if not 14 <= edad <= 100:
            raise ValueError("La edad debe estar entre 14 y 100.")
    datos["edad"] = edad

    instagram = datos["instagram"]
    if instagram is not None:
        instagram = str(instagram).strip()
        if len(instagram) > 30 or re.search(r"\s", instagram):
            raise ValueError("Instagram no puede tener espacios ni superar 30 caracteres.")
    datos["instagram"] = instagram

    if datos["ciudad"] is not None and datos["ciudad"] not in {
        "Coquimbo", "La Serena", "Santiago", "Otra Ciudad"
    }:
        raise ValueError("Ciudad no permitida.")
    if datos["medio_contacto"] is not None and datos["medio_contacto"] not in {
        "Instagram", "WhatsApp", "Recomendación"
    }:
        raise ValueError("Medio de contacto no permitido.")
    if datos["estilo"] not in ESTILOS:
        raise ValueError("Estilo no permitido.")
    if datos["zona_cuerpo"] not in ZONAS:
        raise ValueError("Zona del cuerpo no permitida.")
    if datos["tamano"] not in TAMANOS:
        raise ValueError("Tamaño no permitido.")

    monto_cotizado = _convertir_monto(datos["monto_cotizado"], "monto_cotizado")
    if monto_cotizado <= 0:
        raise ValueError("El monto cotizado debe ser mayor a cero.")
    datos["monto_cotizado"] = monto_cotizado

    estado = datos["estado_caja"]
    if estado not in ESTADOS_COTIZACION:
        raise ValueError("Estado de cotización no permitido.")
    monto_abono = _convertir_monto(datos["monto_abono"], "monto_abono")
    if monto_abono < 0 or monto_abono > monto_cotizado:
        raise ValueError("El abono debe ser positivo o cero y no superar la cotización.")
    if 0 < monto_abono < PAGO_MINIMO:
        raise ValueError(
            "El abono es menor a $20.000 y la base de datos no permite registrarlo."
        )
    if estado == "Solo cotizando" and monto_abono > 0:
        raise ValueError("Una cotización 'Solo cotizando' no puede tener abonos.")
    if estado in {"Abonado/confirmado", "Finalizado"} and monto_abono < PAGO_MINIMO:
        raise ValueError(f"El estado {estado} requiere un abono de al menos $20.000.")
    if estado == "Abono pendiente" and monto_abono >= PAGO_MINIMO:
        raise ValueError("'Abono pendiente' requiere un monto menor a $20.000.")
    datos["monto_abono"] = monto_abono

    encuesta = datos["resultado_encuesta"]
    if encuesta is not None:
        encuesta = _convertir_entero(encuesta, "resultado_encuesta")
        if estado != "Finalizado" or not 1 <= encuesta <= 5:
            raise ValueError("La encuesta solo se permite para sesiones finalizadas (1 a 5).")
    datos["resultado_encuesta"] = encuesta

    observaciones = datos["observaciones"]
    if observaciones is not None:
        observaciones = str(observaciones)
        if len(observaciones) > 500:
            raise ValueError("Observaciones no puede superar 500 caracteres.")
    datos["observaciones"] = observaciones

    fecha_cita = (
        _convertir_fecha(datos["fecha_cita"], "fecha_cita")
        if datos["fecha_cita"] is not None else None
    )
    hora_cita = (
        _convertir_hora(datos["hora_bloque"], "hora_bloque")
        if datos["hora_bloque"] is not None else None
    )
    fecha_reagendada = (
        _convertir_fecha(datos["fecha_cita_reagendada"], "fecha_cita_reagendada")
        if datos["fecha_cita_reagendada"] is not None else None
    )
    hora_reagendada = (
        _convertir_hora(datos["hora_bloque_reagendada"], "hora_bloque_reagendada")
        if datos["hora_bloque_reagendada"] is not None else None
    )

    if fecha_cita and fecha_cita < date(2020, 1, 1):
        raise ValueError("fecha_cita debe ser posterior al 01-01-2020.")
    if fecha_reagendada and fecha_reagendada < date(2020, 1, 1):
        raise ValueError("fecha_cita_reagendada debe ser posterior al 01-01-2020.")
    if fecha_cita is None and hora_cita is not None:
        raise ValueError("hora_bloque requiere fecha_cita.")
    if fecha_cita is not None and hora_cita is None:
        raise ValueError("fecha_cita requiere hora_bloque.")
    if fecha_reagendada is None and hora_reagendada is not None:
        raise ValueError("hora_bloque_reagendada requiere fecha_cita_reagendada.")
    if fecha_reagendada is not None:
        if fecha_cita is None or hora_reagendada is None:
            raise ValueError("Una reprogramación requiere fecha y hora originales y nuevas.")
        if fecha_reagendada <= fecha_cita or monto_abono < PAGO_MINIMO:
            raise ValueError("La reprogramación requiere fecha posterior y abono mínimo.")
    if estado in {"Abonado/confirmado", "Finalizado"} and fecha_cita is None:
        raise ValueError(f"El estado {estado} requiere fecha_cita.")
    if estado in {"Solo cotizando", "Abono pendiente"} and (
        fecha_cita is not None or hora_cita is not None
    ):
        raise ValueError(f"El estado {estado} no debe tener una cita.")

    motivo = datos["motivo"]
    if motivo is not None:
        motivo = str(motivo).strip()
    necesita_motivo = estado == "Cancelado" or fecha_reagendada is not None
    if necesita_motivo and not motivo:
        raise ValueError("El motivo es obligatorio para cancelar o reagendar.")
    if motivo is not None and motivo not in {
        "Cliente no asistió",
        "Reprogramación por cliente",
        "Imprevisto del tatuador",
        "Sin respuesta a confirmación",
        "Abono retenido por reagendamiento excedido",
    }:
        raise ValueError("Motivo no permitido.")
    if estado == "Cancelado" and fecha_cita is None:
        raise ValueError(
            "No se puede guardar el motivo de cancelación sin una fecha de cita."
        )
    if estado == "Cancelado" and fecha_reagendada is not None:
        raise ValueError("Una cotización cancelada no puede incluir una reprogramación.")
    datos["motivo"] = motivo

    fecha_cotizacion = (
        _convertir_fecha(datos["fecha_cotizacion"], "fecha_cotizacion")
        if datos["fecha_cotizacion"] is not None else None
    )
    if fecha_cotizacion and (
        fecha_cotizacion < date(2020, 1, 1)
        or fecha_cotizacion > date.today()
        or (fecha_cita and fecha_cotizacion > fecha_cita)
    ):
        raise ValueError("fecha_cotizacion no puede ser futura ni posterior a la cita.")
    datos["fecha_cita"] = fecha_cita
    datos["hora_bloque"] = hora_cita
    datos["fecha_cita_reagendada"] = fecha_reagendada
    datos["hora_bloque_reagendada"] = hora_reagendada
    datos["fecha_cotizacion"] = fecha_cotizacion
    return datos


def _eventos_cita(datos, id_tatuador, id_motivo):
    estado = datos["estado_caja"]
    if estado == "Cancelado":
        return [
            {
                "fecha": datos["fecha_cita"],
                "hora": datos["hora_bloque"],
                "estado": "Cancelada",
                "id_motivo": id_motivo,
                "id_tatuador": id_tatuador,
            }
        ]
    if estado not in ESTADOS_CITAS:
        return []
    if datos["fecha_cita_reagendada"] is not None:
        estado_cita_actual = "Atendida" if estado == "Finalizado" else "Reagendada"
        estado_cita_anterior = "Reagendada" if estado == "Finalizado" else "Cancelada"
        return [
            {
                "fecha": datos["fecha_cita"],
                "hora": datos["hora_bloque"],
                "estado": estado_cita_anterior,
                "id_motivo": id_motivo,
                "id_tatuador": id_tatuador,
            },
            {
                "fecha": datos["fecha_cita_reagendada"],
                "hora": datos["hora_bloque_reagendada"],
                "estado": estado_cita_actual,
                "id_motivo": id_motivo,
                "id_tatuador": id_tatuador,
                "es_reagendamiento": True,
            },
        ]
    return [
        {
            "fecha": datos["fecha_cita"],
            "hora": datos["hora_bloque"],
            "estado": ESTADOS_CITAS[estado],
            "id_motivo": None,
            "id_tatuador": id_tatuador,
        }
    ]


def _resultado_fila(numero_fila, id_fila, estado, detalle, datos=None, crudo=None):
    return {
        "fila": numero_fila,
        "id_fila": str(id_fila) if id_fila is not None else "",
        "estado": estado,
        "detalle": detalle,
        "datos": datos,
        "_crudo": crudo,
    }


def _analizar_fila(cur, fila, numero_fila, actor, vistos):
    if not _hay_datos(fila):
        return None

    _crudo = {
        columna: _normalizar_valor_opcional(fila.get(columna))
        for columna in COLUMNAS_ENTRADA
    }

    id_fila_raw = _normalizar_valor_opcional(fila.get("id_fila"))
    try:
        id_fila = uuid.UUID(str(id_fila_raw))
    except (ValueError, AttributeError, TypeError):
        return _resultado_fila(
            numero_fila,
            id_fila_raw,
            "error",
            "Falta un id_fila válido. Descarga y vuelve a subir la planilla preparada.",
            crudo=_crudo,
        )

    if id_fila in vistos["ids"]:
        return _resultado_fila(
            numero_fila, id_fila, "error", "El id_fila aparece repetido en esta planilla.",
            crudo=_crudo,
        )
    vistos["ids"].add(id_fila)
    huella = _huella_fila(fila)

    cur.execute(
        """
        SELECT huella_contenido, id_cotizacion
        FROM public.importacion_filas
        WHERE id_fila = %s
        """,
        (id_fila,),
    )
    importada = cur.fetchone()
    if importada:
        if importada["huella_contenido"].strip() == huella:
            return _resultado_fila(
                numero_fila, id_fila, "ya_importada", "Esta fila ya fue importada.",
                crudo=_crudo,
            )
        return _resultado_fila(
            numero_fila,
            id_fila,
            "error",
            "El id_fila ya se importó con otros datos. No cambies una fila importada; crea una fila nueva.",
            crudo=_crudo,
        )

    revision = _normalizar_valor_opcional(fila.get("revision"))
    if revision != "OK":
        detalle = (
            str(revision)
            if revision
            else "No se calculó la columna revision. Abre y guarda el Excel en Excel o Google Sheets y vuelve a subirlo."
        )
        return _resultado_fila(numero_fila, id_fila, "error", detalle, crudo=_crudo)

    try:
        datos = _parsear_fila(fila, numero_fila)
    except ValueError as exc:
        return _resultado_fila(numero_fila, id_fila, "error", str(exc), crudo=_crudo)

    id_tatuador = None
    if actor["rol"] == "tatuador":
        cur.execute(
            """
            SELECT id_usuario, nombre
            FROM public.usuarios
            WHERE nombre = %s AND rol = 'tatuador' AND activo IS TRUE
            """,
            (datos["tatuador"],),
        )
        tatuadores = cur.fetchall()
        if (
            len(tatuadores) != 1
            or tatuadores[0]["id_usuario"] != actor["id_usuario"]
        ):
            return _resultado_fila(
                numero_fila,
                id_fila,
                "omitida",
                "Tu rol solo permite importar filas asignadas a tu usuario.",
                crudo=_crudo,
            )
        id_tatuador = tatuadores[0]["id_usuario"]
    else:
        cur.execute(
            """
            SELECT id_usuario, nombre, rol
            FROM public.usuarios
            WHERE nombre = %s AND rol IN ('dueno', 'tatuador') AND activo IS TRUE
            """,
            (datos["tatuador"],),
        )
        coincidientes = cur.fetchall()
        if coincidientes:
            id_tatuador = coincidientes[0]["id_usuario"]
        else:
            cur.execute(
                """
                SELECT id_usuario
                FROM public.usuarios
                WHERE rol = 'tatuador' AND activo IS TRUE
                LIMIT 1
                """,
            )
            cualquier_tatuador = cur.fetchone()
            if cualquier_tatuador:
                id_tatuador = cualquier_tatuador["id_usuario"]
            else:
                return _resultado_fila(
                    numero_fila,
                    id_fila,
                    "error",
                    "No existe un tatuador activo con ese nombre.",
                    crudo=_crudo,
                )

    requiere_motivo = (
        datos["estado_caja"] == "Cancelado"
        or datos["fecha_cita_reagendada"] is not None
    )
    id_motivo = None
    if requiere_motivo:
        cur.execute(
            "SELECT id_motivo FROM public.motivos WHERE descripcion = %s",
            (datos["motivo"],),
        )
        motivo = cur.fetchone()
        if not motivo:
            return _resultado_fila(
                numero_fila, id_fila, "error", "No se encontró el motivo en la tabla motivos."
            )
        id_motivo = motivo["id_motivo"]

    identidad = (
        datos["nombre"].casefold(),
        datos["apellido"].casefold(),
        datos["correo"].casefold(),
    )
    identidad_previa = vistos["clientes"].get(datos["telefono"])
    if identidad_previa is not None and identidad_previa != identidad:
        return _resultado_fila(
            numero_fila,
            id_fila,
            "error",
            "El teléfono aparece con datos de cliente diferentes en la misma planilla.",
        )

    cur.execute(
        "SELECT id_cliente FROM public.clientes WHERE telefono = %s",
        (datos["telefono"],),
    )
    cliente = cur.fetchone()
    datos["id_cliente_existente"] = cliente["id_cliente"] if cliente else None
    datos["id_tatuador"] = id_tatuador
    datos["id_motivo"] = id_motivo
    datos["eventos_cita"] = _eventos_cita(datos, datos["id_tatuador"], id_motivo)
    slots = []
    for evento in datos["eventos_cita"]:
        if evento["estado"] not in {"Agendada", "Reagendada"}:
            continue
        slot = (evento["fecha"], evento["hora"], evento["id_tatuador"])
        if slot in vistos["bloques"]:
            return _resultado_fila(
                numero_fila,
                id_fila,
                "error",
                "El bloque horario está repetido en otra fila de esta planilla.",
                crudo=_crudo,
            )
        cur.execute(
            "SELECT public.fn_bloque_disponible(%s, %s, %s) AS disponible",
            slot,
        )
        disponibilidad = cur.fetchone()
        if not disponibilidad or not disponibilidad["disponible"]:
            return _resultado_fila(
                numero_fila,
                id_fila,
                "error",
                "El bloque horario ya está reservado para ese tatuador.",
                crudo=_crudo,
            )
        slots.append(slot)

    datos["identidad_cliente"] = identidad
    datos["slots_activos"] = slots
    resultado = _resultado_fila(numero_fila, id_fila, "lista", "Lista para importar.", datos, crudo=_crudo)
    resultado["huella"] = huella
    return resultado


def _marcar_fila_vista(resultado, vistos):
    if resultado["estado"] != "lista":
        return
    datos = resultado["datos"]
    vistos["clientes"][datos["telefono"]] = datos["identidad_cliente"]
    vistos["bloques"].update(datos["slots_activos"])


def _analizar_planilla(cur, contenido, id_usuario):
    df = _leer_planilla(contenido)
    usuario = _obtener_usuario(cur, id_usuario)
    vistos = {"ids": set(), "clientes": {}, "bloques": set()}
    resultados = []
    for indice, fila in df.iterrows():
        _crudo_planilla = {
            columna: _normalizar_valor_opcional(fila.get(columna))
            for columna in COLUMNAS_ENTRADA
        }
        try:
            resultado = _analizar_fila(cur, fila, indice + 2, usuario, vistos)
        except ValueError as exc:
            resultado = _resultado_fila(indice + 2, "", "error", str(exc), crudo=_crudo_planilla)
        if resultado is None:
            continue
        resultados.append(resultado)
        _marcar_fila_vista(resultado, vistos)
    return usuario, resultados


def _resumen(resultados):
    filas_resumen = []
    for fila in resultados:
        entrada = {
            clave: valor
            for clave, valor in fila.items()
            if clave not in {"datos", "huella", "_crudo"}
        }
        datos = fila.get("datos")
        fuente = datos if isinstance(datos, dict) and datos else (fila.get("_crudo") or {})

        nombre = fuente.get("nombre", "") or ""
        apellido = fuente.get("apellido", "") or ""
        cliente = f"{nombre} {apellido}".strip()
        telefono_raw = fuente.get("telefono")
        telefono = str(telefono_raw) if telefono_raw not in (None, "") else ""
        estado_caja = fuente.get("estado_caja") or ""

        monto_cotizado = ""
        try:
            mc = fuente.get("monto_cotizado")
            if mc is not None:
                monto_cotizado = f"${mc:,.0f}"
        except (ValueError, TypeError):
            monto_cotizado = ""

        monto_abono = ""
        try:
            ma = fuente.get("monto_abono")
            if ma is not None:
                monto_abono = f"${ma:,.0f}"
        except (ValueError, TypeError):
            monto_abono = ""

        fecha_cita = ""
        try:
            fc = fuente.get("fecha_cita")
            if fc:
                fecha_cita = fc.strftime("%d-%m-%Y") if hasattr(fc, "strftime") else str(fc)
        except (ValueError, TypeError, AttributeError):
            fecha_cita = ""

        hora_bloque = ""
        try:
            hb = fuente.get("hora_bloque")
            if hb:
                hora_bloque = hb.strftime("%H:%M") if hasattr(hb, "strftime") else str(hb)
        except (ValueError, TypeError, AttributeError):
            hora_bloque = ""

        resumen_fila = {
            "cliente": cliente,
            "telefono": telefono,
            "estado_caja": estado_caja,
            "monto_cotizado": monto_cotizado,
            "monto_abono": monto_abono,
            "fecha_cita": fecha_cita,
            "hora_bloque": hora_bloque,
        }
        entrada["resumen_fila"] = resumen_fila
        filas_resumen.append(entrada)
    return {
        "total": len(resultados),
        "listos": sum(fila["estado"] == "lista" for fila in resultados),
        "importadas": sum(fila["estado"] == "importada" for fila in resultados),
        "ya_importadas": sum(fila["estado"] == "ya_importada" for fila in resultados),
        "omitidas": sum(fila["estado"] == "omitida" for fila in resultados),
        "errores": sum(fila["estado"] == "error" for fila in resultados),
        "filas": filas_resumen,
    }


def previsualizar_planilla(contenido, id_usuario):
    """Valida la planilla con consultas de lectura; no modifica la base."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            _, resultados = _analizar_planilla(cur, contenido, id_usuario)
            resumen = _resumen(resultados)
        conn.rollback()
        return resumen
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _insertar_fila(cur, resultado, id_usuario):
    fila = resultado["datos"]
    cur.execute("SAVEPOINT importar_planilla_fila")
    try:
        cur.execute(
            """
            INSERT INTO public.clientes
                (nombre, apellido, telefono, correo, instagram, sexo, edad,
                 ciudad, medio_contacto, id_usuario_creador)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (telefono) DO NOTHING
            RETURNING id_cliente
            """,
            (
                fila["nombre"], fila["apellido"], fila["telefono"], fila["correo"],
                fila["instagram"], fila["sexo"], fila["edad"], fila["ciudad"],
                fila["medio_contacto"], id_usuario,
            ),
        )
        cliente = cur.fetchone()
        if cliente:
            id_cliente = cliente["id_cliente"]
        else:
            cur.execute(
                "SELECT id_cliente FROM public.clientes WHERE telefono = %s",
                (fila["telefono"],),
            )
            cliente = cur.fetchone()
            if not cliente:
                raise ValueError("No se pudo resolver el cliente por teléfono.")
            id_cliente = cliente["id_cliente"]

        cur.execute(
            """
            INSERT INTO public.tatuajes (estilo, categoria, zona_cuerpo, tamano)
            VALUES (%s, %s, %s, %s)
            RETURNING id_tatuaje
            """,
            (fila["estilo"], fila["categoria"], fila["zona_cuerpo"], fila["tamano"]),
        )
        id_tatuaje = cur.fetchone()["id_tatuaje"]

        if fila["fecha_cotizacion"] is None:
            cur.execute(
                """
                INSERT INTO public.cotizaciones
                    (id_cliente, id_tatuaje, id_tatuador, monto_cotizado,
                     estado_caja, observaciones, resultado_encuesta)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id_cotizacion
                """,
                (
                    id_cliente, id_tatuaje, fila["id_tatuador"], fila["monto_cotizado"],
                    fila["estado_caja"], fila["observaciones"], fila["resultado_encuesta"],
                ),
            )
        else:
            cur.execute(
                """
                INSERT INTO public.cotizaciones
                    (id_cliente, id_tatuaje, id_tatuador, monto_cotizado,
                     estado_caja, observaciones, resultado_encuesta, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id_cotizacion
                """,
                (
                    id_cliente, id_tatuaje, fila["id_tatuador"], fila["monto_cotizado"],
                    fila["estado_caja"], fila["observaciones"], fila["resultado_encuesta"],
                    datetime.combine(fila["fecha_cotizacion"], time.min),
                ),
            )
        id_cotizacion = cur.fetchone()["id_cotizacion"]

        if fila["monto_abono"] > 0:
            cur.execute(
                """
                INSERT INTO public.pagos
                    (id_cotizacion, monto, tipo_pago, id_usuario_registra)
                VALUES (%s, %s, 'Abono', %s)
                """,
                (id_cotizacion, fila["monto_abono"], id_usuario),
            )

        for evento in fila["eventos_cita"]:
            cur.execute(
                """
                INSERT INTO public.citas
                    (id_cotizacion, fecha_cita, hora_bloque, estado_cita,
                     id_motivo, id_tatuador, es_reagendamiento)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    id_cotizacion, evento["fecha"], evento["hora"], evento["estado"],
                    evento["id_motivo"], evento["id_tatuador"],
                    evento.get("es_reagendamiento", False),
                ),
            )

        cur.execute(
            """
            INSERT INTO public.importacion_filas
                (id_fila, huella_contenido, id_cotizacion, id_usuario_importa)
            VALUES (%s, %s, %s, %s)
            """,
            (resultado["id_fila"], resultado["huella"], id_cotizacion, id_usuario),
        )
    except Exception:
        cur.execute("ROLLBACK TO SAVEPOINT importar_planilla_fila")
        raise
    finally:
        cur.execute("RELEASE SAVEPOINT importar_planilla_fila")
    return id_cotizacion


def importar_planilla(contenido, id_usuario):
    """Importa por fila con savepoints; solo se llama tras confirmar en la interfaz."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            _, resultados = _analizar_planilla(cur, contenido, id_usuario)
            for resultado in resultados:
                if resultado["estado"] != "lista":
                    continue
                try:
                    _insertar_fila(cur, resultado, id_usuario)
                except Exception as exc:
                    resultado["estado"] = "error"
                    resultado["detalle"] = f"No se pudo importar: {exc}"
                else:
                    resultado["estado"] = "importada"
                    resultado["detalle"] = "Importada correctamente."
            conn.commit()
        return _resumen(resultados)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
