# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""Configuración por variables de entorno. Los secretos llegan como archivo (VAR_FILE, Podman secret)."""
import hashlib
import logging
import os
import re
from pathlib import Path
from typing import Literal, overload

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

# Perfil del servicio: lo escribe el generador. `cuentas_entrantes` son las cuentas cuyo token acepta el verificador (ADR 0006 v2).
PERFIL = {"cuentas_entrantes": ("SA-01", "SA-02", "SA-03")}


@overload
def leer(nombre: str, defecto: str, *, obligatorio: bool = False) -> str: ...
@overload
def leer(nombre: str, defecto: None = None, *, obligatorio: Literal[True]) -> str: ...
@overload
def leer(nombre: str, defecto: None = None, *, obligatorio: bool = False) -> str | None: ...
def leer(nombre: str, defecto: str | None = None, *, obligatorio: bool = False) -> str | None:
    """Con `defecto` o `obligatorio=True` el resultado es `str`: las sobrecargas se lo dicen a mypy (DT-79)."""
    ruta = os.environ.get(f"{nombre}_FILE")
    valor = Path(ruta).read_text().strip() if ruta else os.environ.get(nombre, defecto)
    if obligatorio and valor is None:
        raise RuntimeError(f"Falta la variable de entorno {nombre} (o {nombre}_FILE).")
    return valor


def exigir_modo_desarrollo(variable: str, clave: str) -> None:
    """DT-29 (A02:2025, A10:2025): los adaptadores de memoria pierden los datos al reiniciar y, en producción, fallarían en silencio
    (sin dispositivos, sin alertas, sin trazas). Solo arrancan con MODO=desarrollo, valor exacto; sin él, el servicio no arranca."""
    if leer("MODO") != "desarrollo":
        raise RuntimeError(f"{variable}={clave!r} solo se permite con MODO=desarrollo: los adaptadores de memoria no guardan nada y en producción "
                           "fallarían en silencio. Usa la clave de producción o, solo en desarrollo, define MODO=desarrollo.")
    logging.getLogger(__name__).warning("MODO=desarrollo con %s=%r: los datos no se guardan. No usar en producción.", variable, clave)


def _limpiar_pem(pem: str, etiqueta: str) -> str:
    """Reconstruye un PEM deformado por un formulario web sin relajar la validación posterior."""
    pem = re.sub(r"\\+n", "\n", pem)
    pem = pem.replace("\u200b", "").replace("\ufeff", "").replace("\u00a0", " ").replace("\u202f", " ")
    if "-----BEGIN" not in pem:
        cuerpo = "".join(pem.split())
        pem = f"-----BEGIN {etiqueta}-----\n" + "\n".join(cuerpo[i:i + 64] for i in range(0, len(cuerpo), 64)) \
            + f"\n-----END {etiqueta}-----\n"
    return pem


def _cargar(nombre: str, cargar, tipo, que: str):
    """Analiza una clave PEM. Si no es Ed25519, el servicio no arranca; el error nunca muestra la clave."""
    pem = leer(nombre)
    if pem is None:
        return None
    texto = _limpiar_pem(pem, "PRIVATE KEY" if que == "privada" else "PUBLIC KEY")
    try:
        clave = cargar(texto.encode())
    except (ValueError, TypeError):
        clave = None
    if not isinstance(clave, tipo) and tipo is Ed25519PublicKey:
        # Si pegaron la privada en el campo de la pública, derivamos la pública sin exponer la privada.
        try:
            privada = serialization.load_pem_private_key(texto.encode(), password=None)
            clave = privada.public_key() if isinstance(privada, Ed25519PrivateKey) else None
        except (ValueError, TypeError):
            clave = None
    if not isinstance(clave, tipo):
        raise RuntimeError(
            f"{nombre} no es una clave {que} Ed25519 "
            f"(longitud={len(pem)}, no_ascii={any(ord(c) > 127 for c in pem)}, "
            f"sha256={hashlib.sha256(pem.encode()).hexdigest()[:12]})"
        ) from None
    return clave


def clave_privada(cuenta: str) -> Ed25519PrivateKey:
    """Privada con la que este servicio firma como `cuenta` (ADR 0006 v2), en JWT_SA_0X_PRIVADA(_FILE). Obligatoria."""
    nombre = f"JWT_{cuenta.replace('-', '_')}_PRIVADA"
    clave = _cargar(nombre, lambda b: serialization.load_pem_private_key(b, password=None), Ed25519PrivateKey, "privada")
    if clave is None:
        raise RuntimeError(f"Falta la variable de entorno {nombre} (o {nombre}_FILE).")
    return clave


def claves_publicas() -> dict[str, Ed25519PublicKey]:
    """Pública de cada cuenta que puede llamar a este servicio (ADR 0006 v2), en JWT_SA_0X_PUBLICA(_FILE)."""
    return {c: v for c in PERFIL["cuentas_entrantes"]
            if (v := _cargar(f"JWT_{c.replace('-', '_')}_PUBLICA", serialization.load_pem_public_key, Ed25519PublicKey, "pública"))}
