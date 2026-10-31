from rest_framework import viewsets

from .permisos import RolPermitido


class VistaDePyme(viewsets.GenericViewSet):
    """Base de las vistas con datos de una PYME. La PYME sale del token del usuario, nunca de la petición (§6).
    Un recurso de otra PYME no existe para quien consulta: 404 (RF-02)."""

    modelo = None
    permission_classes = [RolPermitido]
    roles_por_accion: dict = {}

    def get_queryset(self):
        return self.modelo.objects.de(self.request.user.pyme)
