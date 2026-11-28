"""Carga perezosa de privadas de servicio para los clientes salientes.

Los secretos llegan por variable de entorno o por archivo (`JWT_<CUENTA>_PRIVADA_FILE`,
Podman secret), nunca por argumentos de línea de comandos ni por logs. Si no hay una
clave Ed25519 válida se devuelve None: quien emite el token decide fallar cerrado.
"""
import json
import logging
import os
import re
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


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


def _limpiar_pem(pem: str) -> str:
    """Reconstruye un PEM deformado por un formulario web sin relajar la validación posterior.

    Mismo criterio que `arranque.config._limpiar_pem`: el sembrador lee estas mismas variables
    fuera del arranque HTTP, así que necesita tolerar los `\n` literales que guarda Render.
    """
    pem = re.sub(r"\\+n", "\n", pem)
    pem = pem.replace("\u200b", "").replace("\ufeff", "").replace("\u00a0", " ").replace("\u202f", " ")
    if "-----BEGIN" not in pem:
        cuerpo = "".join(pem.split())
        pem = "-----BEGIN PRIVATE KEY-----\n" + "\n".join(cuerpo[i:i + 64] for i in range(0, len(cuerpo), 64)) \
            + "\n-----END PRIVATE KEY-----\n"
    return pem


def clave_privada(cuenta: str) -> Ed25519PrivateKey | None:
    nombre = f"JWT_{cuenta.replace('-', '_')}_PRIVADA"
    pem = leer_secreto(nombre)
    if not pem:
        return None
    pem = _limpiar_pem(pem)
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
