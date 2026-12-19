"""Carga de la clave privada con la que el núcleo firma tokens de servicio (ADR 0006). Una sola fuente para los cinco clientes."""
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def cargar_clave_ed25519(pem: str) -> Ed25519PrivateKey:
    clave = serialization.load_pem_private_key(pem.encode(), password=None)
    if not isinstance(clave, Ed25519PrivateKey):
        raise RuntimeError("La clave de servicio no es Ed25519.")  # el mensaje no incluye la clave
    return clave
