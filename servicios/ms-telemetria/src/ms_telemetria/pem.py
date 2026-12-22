# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""Reconstruye un PEM deformado por un formulario web sin relajar la validación posterior. Módulo hoja, sin dependencias."""
import re


def limpiar_pem(pem: str, etiqueta: str) -> str:
    """`etiqueta` («PRIVATE KEY» o «PUBLIC KEY») solo se usa si el valor llegó sin cabecera."""
    pem = re.sub(r"\\+n", "\n", pem)
    pem = pem.replace("\u200b", "").replace("\ufeff", "").replace("\u00a0", " ").replace("\u202f", " ")
    if "-----BEGIN" not in pem:
        cuerpo = "".join(pem.split())
        pem = f"-----BEGIN {etiqueta}-----\n" + "\n".join(cuerpo[i:i + 64] for i in range(0, len(cuerpo), 64)) \
            + f"\n-----END {etiqueta}-----\n"
    return pem
