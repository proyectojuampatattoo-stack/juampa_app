import re
import os

os.chdir('C:\Users\silvi\Desktop\juampa_app')
with open('frontend/streamlit/vistas/cotizacion.py', 'r') as f:
    content = f.read()
matches = re.findall(r'st\.session_state\.(\w+)', content)
unique = sorted(set(matches))
with open('session_state_keys.txt', 'w') as f:
    for k in unique:
        f.write(k + '\n')
print(unique)