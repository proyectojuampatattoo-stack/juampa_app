"""Prueba de sintaxis: compila todos los .py de frontend/, backend/ y tests/."""
import py_compile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def _todos_los_py():
    """Devuelve lista de rutas a archivos .py bajo frontend/, backend/ y tests/."""
    resultado = []
    for carpeta in ("frontend", "backend", "tests"):
        base = ROOT / carpeta
        for path in base.rglob("*.py"):
            resultado.append(path)
    return resultado


def test_todos_los_python_compilan():
    fallos = []
    for archivo in _todos_los_py():
        try:
            py_compile.compile(str(archivo), doraise=True)
        except py_compile.PyCompileError as exc:
            fallos.append(f"{archivo}: {exc}")
    assert not fallos, "Archivos con error de sintaxis:\n" + "\n".join(fallos)
