"""El sembrador lee las mismas variables que el arranque: un PEM pegado con \\n literales debe servir."""
from cryptography.hazmat.primitives import serialization

from ms_prediccion.adaptadores.salida.claves_de_servicio import clave_privada

from tests.claves import PARES


def _pem_privada(clave):
    return clave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                               serialization.NoEncryption()).decode()


def test_la_privada_con_saltos_escapados_se_carga_para_firmar(monkeypatch):
    pem = _pem_privada(PARES["SA-03"])
    monkeypatch.setenv("JWT_SA_03_PRIVADA", pem.replace("\n", "\\n"))

    carga = clave_privada("SA-03")

    assert carga.public_key().public_bytes_raw() == PARES["SA-03"].public_key().public_bytes_raw()
