import math
import numbers
import pandas as pd
import io
from app.core.database import get_db_connection


def _normalizar_valor_opcional(valor):
    if valor is None:
        return None
    if isinstance(valor, numbers.Real) and math.isnan(float(valor)):
        return None
    return valor


def cargar_planilla(contenido, id_usuario):
    """Carga un archivo Excel (.xlsx) y valida fila por fila antes de insertar."""
    try:
        df = pd.read_excel(io.BytesIO(contenido), sheet_name="Sesiones")
    except ValueError as e:
        if "Sesiones" in str(e):
            return {"guardadas": 0, "total": 0, "errores": 1, "detalle_errores": ["No se encontró la hoja 'Sesiones' en el archivo."]}
        return {"guardadas": 0, "total": 0, "errores": 1, "detalle_errores": [str(e)]}
    except Exception as e:
        return {"guardadas": 0, "total": 0, "errores": 1, "detalle_errores": [str(e)]}

    total = len(df)
    guardadas = 0
    reutilizadas = 0
    errores = 0
    detalle_errores = []

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            for idx, fila in df.iterrows():
                cur.execute("SAVEPOINT cargar_planilla_fila")
                try:
                    # Validar campos obligatorios básicos
                    nombre = _normalizar_valor_opcional(fila.get("nombre"))
                    apellido = _normalizar_valor_opcional(fila.get("apellido"))
                    telefono = _normalizar_valor_opcional(fila.get("telefono"))
                    correo = _normalizar_valor_opcional(fila.get("correo"))

                    if telefono is not None:
                        if isinstance(telefono, numbers.Integral):
                            telefono = str(int(telefono))
                        elif isinstance(telefono, numbers.Real) and float(telefono).is_integer():
                            telefono = str(int(telefono))
                        else:
                            telefono = str(telefono).strip()

                    if not nombre or not apellido or not telefono or not correo:
                        errores += 1
                        detalle_errores.append(f"Fila {idx + 2}: faltan campos obligatorios")
                        continue

                    # Conciliar por teléfono: mismo teléfono = mismo cliente
                    cur.execute(
                        "SELECT id_cliente FROM public.clientes WHERE telefono = %s",
                        (telefono,),
                    )
                    fila_cliente = cur.fetchone()

                    if fila_cliente:
                        id_cliente = fila_cliente["id_cliente"]
                        reutilizadas += 1
                        detalle_errores.append(
                            f"Fila {idx + 2}: Cliente reutilizado por teléfono existente"
                        )
                    else:
                        instagram = _normalizar_valor_opcional(fila.get("instagram"))
                        sexo = _normalizar_valor_opcional(fila.get("sexo"))
                        edad = _normalizar_valor_opcional(fila.get("edad"))
                        ciudad = _normalizar_valor_opcional(fila.get("ciudad"))
                        medio_contacto = _normalizar_valor_opcional(
                            fila.get("medio_contacto")
                        )
                        if isinstance(edad, numbers.Real) and float(edad).is_integer():
                            edad = int(edad)

                        cur.execute(
                            """
                            INSERT INTO public.clientes
                                (nombre, apellido, telefono, correo, instagram,
                                 sexo, edad, ciudad, medio_contacto, id_usuario_creador)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            RETURNING id_cliente
                            """,
                            (
                                nombre, apellido, telefono, correo,
                                instagram, sexo, edad, ciudad, medio_contacto,
                                id_usuario,
                            ),
                        )
                        id_cliente = cur.fetchone()["id_cliente"]
                        guardadas += 1
                except Exception as e:
                    cur.execute("ROLLBACK TO SAVEPOINT cargar_planilla_fila")
                    errores += 1
                    detalle_errores.append(f"Fila {idx + 2}: {str(e)}")
                finally:
                    cur.execute("RELEASE SAVEPOINT cargar_planilla_fila")
            conn.commit()
    except Exception as e:
        conn.rollback()
        raise
    finally:
        conn.close()

    return {
        "guardadas": guardadas,
        "reutilizadas": reutilizadas,
        "total": total,
        "errores": errores,
        "detalle_errores": detalle_errores,
    }
