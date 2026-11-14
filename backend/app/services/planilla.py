import pandas as pd
import io
from app.core.database import get_db_connection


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
                try:
                    # Validar campos obligatorios básicos
                    nombre = fila.get("nombre")
                    apellido = fila.get("apellido")
                    telefono = fila.get("telefono")
                    correo = fila.get("correo")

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
                                fila.get("instagram"), fila.get("sexo"),
                                fila.get("edad"), fila.get("ciudad"),
                                fila.get("medio_contacto"), id_usuario,
                            ),
                        )
                        id_cliente = cur.fetchone()["id_cliente"]
                        guardadas += 1
                except Exception as e:
                    errores += 1
                    detalle_errores.append(f"Fila {idx + 2}: {str(e)}")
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
