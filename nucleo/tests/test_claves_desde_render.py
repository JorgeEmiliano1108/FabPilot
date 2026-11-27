"""Las claves de servicio llegan desde el dashboard de Render (ADR 0006 v2).

El campo de valor del dashboard es de una línea: un PEM pegado ahí puede conservar
los saltos como la secuencia literal ``\\n``. La configuración debe seguir cargando
la clave; si no, el servicio no arranca (fallo observado en el despliegue de Render).
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization

from tests.claves import PARES


def pem_publica(cuenta: str) -> str:
    """PEM en memoria: la prueba nunca escribe una clave en el repositorio."""
    return PARES[cuenta].public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode()


def variantes(pem: str):
    """Formatos que un campo de una línea puede producir al pegar un PEM."""
    yield "real", pem
    yield "salto_escapado", pem.replace("\n", "\\n")
    yield "doble_escape", pem.replace("\n", "\\\\n")
    yield "espacios", pem.replace("\n", " ")
    yield "una_linea", pem.replace("\n", "")
    yield "crlf", pem.replace("\n", "\r\n")
    yield "base64_sin_cabeceras", "".join(pem.splitlines()[1:-1])
    yield "caracteres_invisibles", pem.replace("\n", "\u200b\n")
    yield "comillas_tipograficas", f"\u201c{pem}\u201d"
    privada = PARES["SA-02"].private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ).decode()
    yield "privada_en_campo_publica", privada


@pytest.mark.parametrize("nombre,valor", list(variantes(pem_publica("SA-02"))), ids=[n for n, _ in variantes(pem_publica("SA-02"))])
def test_un_pem_publico_no_impide_arrancar_el_nucleo_cualquiera_que_sea_su_formato(nombre, valor):
    entorno = os.environ.copy()
    entorno["JWT_SA_02_PUBLICA"] = valor
    entorno.pop("JWT_SA_02_PUBLICA_FILE", None)
    resultado = subprocess.run(
        [sys.executable, "-c", "import config.settings"],
        cwd=Path(__file__).resolve().parents[1],
        env=entorno,
        capture_output=True,
        text=True,
    )
    assert resultado.returncode == 0, f"{nombre}: {resultado.stderr}"
