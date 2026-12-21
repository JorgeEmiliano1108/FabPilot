"""Piezas compartidas de la API interna: el error 422 y la PYME que sale del token (D-07, ADR 0006 v2)."""
from typing import cast

from rest_framework.exceptions import APIException
from rest_framework.request import Request

from .autenticacion import CuentaDeServicio


class SolicitudInvalida(APIException):
    """422: la petición no cumple el esquema. El detalle no incluye el cuerpo recibido."""

    status_code = 422
    default_detail = "La solicitud no cumple el esquema de la API interna."
    default_code = "solicitud_invalida"


def pyme_de(request: Request) -> int:
    """Única fuente de la PYME: el token de servicio verificado (nunca el cuerpo).

    `PermisoDeServicio` ya rechazó a cualquier usuario que no sea una cuenta de servicio, por eso el `cast` es seguro.
    """
    return cast(CuentaDeServicio, request.user).pyme_id
