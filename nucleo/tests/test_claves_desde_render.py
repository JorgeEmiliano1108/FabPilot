"""Las claves de servicio llegan desde el dashboard de Render (ADR 0006 v2).

El campo de valor del dashboard es de una línea: un PEM pegado ahí puede conservar
los saltos como la secuencia literal ``\\n``. La configuración debe seguir cargando
la clave; si no, el servicio no arranca (fallo observado en el despliegue de Render).
"""
import os
import subprocess
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization

from tests.claves import PARES


def pem_publica(cuenta: str) -> str:
    """PEM en memoria: la prueba nunca escribe una clave en el repositorio."""
    return PARES[cuenta].public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode()


def test_un_pem_publico_con_saltos_escapados_no_impide_arrancar_el_nucleo():
    entorno = os.environ.copy()
    entorno["JWT_SA_02_PUBLICA"] = pem_publica("SA-02").replace("\n", "\\n")
    entorno.pop("JWT_SA_02_PUBLICA_FILE", None)
    resultado = subprocess.run(
        [sys.executable, "-c", "import config.settings"],
        cwd=Path(__file__).resolve().parents[1],
        env=entorno,
        capture_output=True,
        text=True,
    )
    assert resultado.returncode == 0, resultado.stderr
