from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status
from rest_framework.decorators import action
from rest_framework.response import Response

from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from .models import Notificacion
from .serializadores import NotificacionSerializador


class NotificacionVista(mixins.ListModelMixin, VistaDePyme):
    """P7 (RF-12): solo el Administrador (Matriz §6.1) ve y marca sus notificaciones de su PYME."""

    modelo = Notificacion
    serializer_class = NotificacionSerializador
    roles_por_accion = {"list": {Rol.ADMIN}, "leer": {Rol.ADMIN}, "leer_todas": {Rol.ADMIN}}

    def get_queryset(self):
        return super().get_queryset().filter(usuario=self.request.user)

    def _marcar(self, queryset):
        from django.utils import timezone
        return queryset.update(leida=True, leida_en=timezone.now())

    @extend_schema(responses={200: NotificacionSerializador})
    @action(detail=True, methods=["post"], url_path="leer")
    def leer(self, request, pk=None):
        marcadas = self._marcar(self.get_queryset().filter(pk=pk))
        if not marcadas:
            from rest_framework.exceptions import NotFound
            raise NotFound("Esa notificación no existe para su usuario.")
        return Response({"detalle": "Notificación marcada como leída."}, status=status.HTTP_200_OK)

    @action(detail=False, methods=["post"], url_path="leer-todas")
    def leer_todas(self, request):
        n = self._marcar(self.get_queryset().filter(leida=False))
        return Response({"detalle": f"{n} notificaciones marcadas como leídas."}, status=status.HTTP_200_OK)
