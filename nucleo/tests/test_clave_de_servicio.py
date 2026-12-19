"""La clave de un token de servicio es siempre Ed25519 (ADR 0006): una clave de otro tipo falla al cargarla, no al firmar."""
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from nucleo_comun.clave_de_servicio import cargar_clave_ed25519


def _pem(clave) -> str:
    return clave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()


def test_carga_una_clave_ed25519():
    assert isinstance(cargar_clave_ed25519(_pem(Ed25519PrivateKey.generate())), Ed25519PrivateKey)


def test_una_clave_de_otro_tipo_se_rechaza_sin_exponerla():
    pem = _pem(ec.generate_private_key(ec.SECP256R1()))
    with pytest.raises(RuntimeError, match="Ed25519") as e:
        cargar_clave_ed25519(pem)
    assert "BEGIN" not in str(e.value)
