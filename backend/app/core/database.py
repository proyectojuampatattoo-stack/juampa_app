import psycopg
from psycopg.rows import dict_row
from app.core.config import settings


def get_db_connection():
    return psycopg.connect(settings.SUPABASE_DB_URL, row_factory=dict_row)


def get_db():
    conn = get_db_connection()
    try:
        yield conn
    finally:
        conn.close()