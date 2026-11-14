"""conftest local para tests/unit - mockee pandas/streamlit y agrega paths de importación."""
import sys
from pathlib import Path
from unittest.mock import MagicMock

if "pandas" not in sys.modules:
    sys.modules["pandas"] = MagicMock()
if "streamlit" not in sys.modules:
    sys.modules["streamlit"] = MagicMock()
if "plotly" not in sys.modules:
    sys.modules["plotly"] = MagicMock()

RAIZ = Path(__file__).resolve().parents[2]  # juampa_app/
for p in [
    str(RAIZ / "backend"),            # app.services, app.core
    str(RAIZ / "frontend" / "streamlit"),  # utils.session, utils.formato, etc.
]:
    if p not in sys.path:
        sys.path.insert(0, p)


class SessionState(dict):
    """Dict que soporta acceso por atributo (st.session_state.user) y por clave (in)."""
    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError:
            raise AttributeError(name)

    def __setattr__(self, name, value):
        self[name] = value


import pytest


@pytest.fixture
def session_state():
    return SessionState()
