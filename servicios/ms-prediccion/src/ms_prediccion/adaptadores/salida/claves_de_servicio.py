"""Carga perezosa de privadas de servicio para los clientes salientes.

Los secretos llegan por variable de entorno o por archivo (`JWT_<CUENTA>_PRIVADA_FILE`,
Podman secret), nunca por argumentos de línea de comandos ni por logs. Si no hay una
clave Ed25519 válida se devuelve None: quien emite el token decide fallar cerrado.
"""
import json
import logging
import os
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ...pem import limpiar_pem


def leer_secreto(nombre: str) -> str | None:
    ruta = os.environ.get(f"{nombre}_FILE")
    if ruta:
        try:
            return Path(ruta).read_text().strip()
        except OSError:
            # Archivo ausente (p. ej. Render no monta /run/secrets): fallar cerrado sin traer la ruta al log.
            logging.getLogger("seguridad").warning(json.dumps({
                "evento": "secreto_no_disponible", "secreto": nombre,
            }, sort_keys=True))
            return None
    return os.environ.get(nombre)


def clave_privada(cuenta: str) -> Ed25519PrivateKey | None:
    nombre = f"JWT_{cuenta.replace('-', '_')}_PRIVADA"
    pem = leer_secreto(nombre)
    if not pem:
        return None
    pem = limpiar_pem(pem, "PRIVATE KEY")
    try:
        clave = serialization.load_pem_private_key(pem.encode(), password=None)
    except (ValueError, TypeError):
        logging.getLogger("seguridad").warning(json.dumps({
            "evento": "clave_de_servicio_invalida", "cuenta": cuenta,
        }, sort_keys=True))
        return None
    if not isinstance(clave, Ed25519PrivateKey):
        logging.getLogger("seguridad").warning(json.dumps({
            "evento": "clave_de_servicio_invalida", "cuenta": cuenta,
        }, sort_keys=True))
        return None
    return clave
