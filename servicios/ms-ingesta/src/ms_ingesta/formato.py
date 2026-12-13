# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.
"""Formato de fechas de la API (ADR 0016, DT-22): RFC 3339 en UTC con sufijo `Z`.

La base guarda UTC; sin esto Pydantic serializa `+00:00` y C-03 emitía el offset local.
La zona del usuario se aplica al mostrar en la app, no en el contrato.
"""
from datetime import datetime, timezone
from typing import Annotated

from pydantic import PlainSerializer, WithJsonSchema


def utc_con_z(valor: datetime) -> str:
    return valor.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


# `format: date-time` se conserva en el OpenAPI: el serializador devuelve texto.
FechaUTC = Annotated[
    datetime,
    PlainSerializer(utc_con_z, return_type=str, when_used="json"),
    WithJsonSchema({"type": "string", "format": "date-time"}),
]
