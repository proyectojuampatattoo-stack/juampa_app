import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).resolve().parents[2] / "backend" / ".env"
load_dotenv(env_path)
