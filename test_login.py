import sys
from getpass import getpass
from pathlib import Path

sys.path.insert(0, str(Path("frontend/streamlit").resolve()))
from utils.auth import iniciar_sesion

correo = input("Correo: ").strip().lower()
clave = getpass("Clave (no se ve al escribir): ").strip()

r = iniciar_sesion(correo, clave)
if r is None:
    print("RESULTADO: None (la funcion de la app rechaza el login)")
else:
    print("RESULTADO:", {k: v for k, v in r.items() if k != "token"})