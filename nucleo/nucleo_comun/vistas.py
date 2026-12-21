from typing import Any, ClassVar, Protocol

from django.db.models import QuerySet
from rest_framework import viewsets

from .permisos import RolPermitido
from .pyme import PymeManager


class ModeloDePyme(Protocol):
    """Lo único que `VistaDePyme` exige de `modelo`: un `objects` que filtra por PYME."""

    objects: ClassVar[PymeManager[Any]]


class VistaDePyme(viewsets.GenericViewSet[Any]):
    """Base de las vistas con datos de una PYME. La PYME sale del token del usuario, nunca de la petición (§6).
    Un recurso de otra PYME no existe para quien consulta: 404 (RF-02)."""

    modelo: type[ModeloDePyme]
    permission_classes = [RolPermitido]
    roles_por_accion: dict[str, Any] = {}

    def get_queryset(self) -> QuerySet[Any]:
        usuario: Any = self.request.user  # `nucleo_comun` no importa las aplicaciones: el modelo de usuario llega por el token
        return self.modelo.objects.de(usuario.pyme)
