"""DT-32: la configuración de pytest convierte cualquier aviso de nuestro código en error.

Los únicos avisos ignorados son de dependencias externas (starlette.testclient, langsmith y la conexión que Alembic
crea dentro de command.upgrade/downgrade), cada uno justificado en `pyproject.toml` y en `docs/deuda-tecnica.md`.
"""
from pathlib import Path

import tomllib


def test_los_avisos_propios_rompen_la_suite():
    raiz = Path(__file__).resolve().parents[2]
    config = tomllib.loads((raiz / "pyproject.toml").read_text())
    filtros = config["tool"]["pytest"]["ini_options"]["filterwarnings"]
    assert "error" in filtros
