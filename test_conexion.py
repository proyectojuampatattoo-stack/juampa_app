import os

import psycopg
from dotenv import load_dotenv

load_dotenv()

url = os.getenv("SUPABASE_DB_URL")

with psycopg.connect(url) as conexion:
    with conexion.cursor() as cursor:
        cursor.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' ORDER BY table_name"
        )
        tablas = cursor.fetchall()

print("Conexión exitosa. Tablas encontradas:")
for (nombre,) in tablas:
    print(" -", nombre)