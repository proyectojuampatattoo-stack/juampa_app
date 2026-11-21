import os
from dotenv import load_dotenv
from pathlib import Path

# Cargar variables de entorno desde backend/.env
_env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(_env_path)


class Settings:
    SUPABASE_DB_URL = os.environ.get("SUPABASE_DB_URL", "")
    SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
    SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")


settings = Settings()