"""RNF-02 / P-U06: la prueba de arquitectura debe PASAR con el código actual y FALLAR si se rompe la regla."""
import ast
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PAQUETE = "ms_prediccion"
PERMITIDO = set(sys.stdlib_module_names) | {"pydantic", PAQUETE}


def lint(cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["lint-imports"], cwd=cwd, capture_output=True, text=True, env={**__import__("os").environ, "PYTHONPATH": str(cwd / "src")})


def test_import_linter_pasa():
    r = lint(RAIZ)
    assert r.returncode == 0, r.stdout + r.stderr


def test_import_linter_falla_si_el_dominio_importa_un_framework(tmp_path):
    copia = tmp_path / "copia"
    shutil.copytree(RAIZ, copia, ignore=shutil.ignore_patterns(".venv", "__pycache__", "tests", ".pytest_cache"))
    modelos = copia / "src" / PAQUETE / "dominio" / "modelos.py"
    modelos.write_text("import sqlalchemy\n" + modelos.read_text())
    r = lint(copia)
    assert r.returncode != 0 and "BROKEN" in r.stdout, r.stdout


def test_import_linter_falla_si_el_dominio_importa_un_adaptador(tmp_path):
    copia = tmp_path / "copia"
    shutil.copytree(RAIZ, copia, ignore=shutil.ignore_patterns(".venv", "__pycache__", "tests", ".pytest_cache"))
    modelos = copia / "src" / PAQUETE / "dominio" / "modelos.py"
    modelos.write_text("from ..adaptadores.salida import tablas\n" + modelos.read_text())
    assert lint(copia).returncode != 0


def test_el_dominio_solo_importa_biblioteca_estandar_y_pydantic():
    """Matriz §2.3 (más estricta que import-linter): lista blanca sobre las importaciones en ejecución."""
    for archivo in (RAIZ / "src" / PAQUETE / "dominio").rglob("*.py"):
        arbol = ast.parse(archivo.read_text())
        bajo_type_checking = {id(n) for g in ast.walk(arbol) if isinstance(g, ast.If) and "TYPE_CHECKING" in ast.unparse(g.test) for n in ast.walk(g)}
        for nodo in ast.walk(arbol):
            if id(nodo) in bajo_type_checking:
                continue
            if isinstance(nodo, ast.Import):
                nombres = [a.name.split(".")[0] for a in nodo.names]
            elif isinstance(nodo, ast.ImportFrom):
                if nodo.level:
                    assert not (nodo.level >= 2), f"{archivo.name}: importa fuera del dominio en ejecución: {ast.unparse(nodo)}"
                    continue
                nombres = [(nodo.module or "").split(".")[0]]
            else:
                continue
            for n in nombres:
                assert n in PERMITIDO, f"{archivo.name}: importación no permitida en el dominio: {n}"
