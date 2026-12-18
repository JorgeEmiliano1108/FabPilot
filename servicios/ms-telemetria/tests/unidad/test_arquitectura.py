# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""RNF-02 / P-U06 (DT-76: una sola fuente, generada en los tres servicios con dominio): la prueba de arquitectura debe PASAR con el código actual y FALLAR si se rompe la regla."""
import ast
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
PAQUETE = "ms_telemetria"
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


# TL-4: los puertos se nombran en lenguaje del dominio y no dejan pasar tipos de la tecnología (ORM, LangChain, HTTP).
TECNOLOGIAS = ["sqlalchemy", "langchain_core", "httpx"]


def copia_del_servicio(tmp_path: Path) -> Path:
    copia = tmp_path / "copia"
    shutil.copytree(RAIZ, copia, ignore=shutil.ignore_patterns(".venv", "__pycache__", "tests", ".pytest_cache"))
    return copia


PERMITIDO_EN_PUERTOS = set(sys.stdlib_module_names) | {PAQUETE}


def importaciones_no_permitidas_en_puertos(carpeta: Path) -> list[str]:
    """Cuenta también las importaciones bajo TYPE_CHECKING, que import-linter excluye (ADR 0012)."""
    no_permitidas = []
    for archivo in sorted(carpeta.rglob("*.py")):
        for nodo in ast.walk(ast.parse(archivo.read_text())):
            if isinstance(nodo, ast.Import):
                nombres = [a.name.split(".")[0] for a in nodo.names]
            elif isinstance(nodo, ast.ImportFrom) and nodo.level:
                destino = (nodo.module or "").split(".")[0]
                if nodo.level > 2 or (nodo.level == 2 and destino != "dominio"):
                    no_permitidas.append(f"{archivo.name}: {'.' * nodo.level}{nodo.module or ''}")
                continue
            elif isinstance(nodo, ast.ImportFrom):
                nombres = [(nodo.module or "").split(".")[0]]
            else:
                continue
            no_permitidas += [f"{archivo.name}: {n}" for n in nombres if n not in PERMITIDO_EN_PUERTOS]
    return no_permitidas


@pytest.mark.parametrize("tecnologia", TECNOLOGIAS)
def test_import_linter_falla_si_un_puerto_importa_un_tipo_de_tecnologia(tmp_path, tecnologia):
    copia = copia_del_servicio(tmp_path)
    salida = copia / "src" / PAQUETE / "puertos" / "salida.py"
    salida.write_text(f"import {tecnologia}\n" + salida.read_text())
    r = lint(copia)
    assert any("TL-4" in linea and "BROKEN" in linea for linea in r.stdout.splitlines()), r.stdout


def test_los_puertos_solo_importan_biblioteca_estandar_y_dominio():
    """TL-4 (más estricta que import-linter): lista blanca sobre TODAS las importaciones, también bajo TYPE_CHECKING."""
    assert importaciones_no_permitidas_en_puertos(RAIZ / "src" / PAQUETE / "puertos") == []


def test_la_lista_blanca_de_puertos_detecta_un_tipo_de_tecnologia_bajo_type_checking(tmp_path):
    (tmp_path / "salida.py").write_text("from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from sqlalchemy.orm import Session\n")
    assert importaciones_no_permitidas_en_puertos(tmp_path) == ["salida.py: sqlalchemy"]
