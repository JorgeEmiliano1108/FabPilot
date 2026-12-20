"""RF-23 / ADR 0034: CRUD mínimo de Componente y Repuesto para R-01.

Denegar por defecto: R-04 solo puede listar (panel de componentes); R-01 crea,
edita y desactiva. Cada cambio queda en la Bitácora de solo inserción.
"""
from django.db import transaction
from django.utils import timezone
from rest_framework import mixins
from rest_framework.decorators import action
from rest_framework.response import Response

from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from .models import Componente, FichaDeModelo, Repuesto
from .serializadores import ComponenteSerializador, FichaDeModeloSerializador, RepuestoSerializador


class _CatalogoVista(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                    mixins.UpdateModelMixin, VistaDePyme):
    def perform_create(self, serializador):
        with transaction.atomic():  # el objeto y su bitácora, juntos o nada (DT-102)
            serializador.save(pyme=self.request.user.pyme, aprobado_por=self.request.user if serializador.validated_data.get("aprobado") else None,
                              aprobado_en=timezone.now() if serializador.validated_data.get("aprobado") else None)
            self._bitacora("crear", serializador.instance)

    def perform_update(self, serializador):
        cambios = serializador.validated_data.get("aprobado")
        with transaction.atomic():
            serializador.save(aprobado_por=self.request.user if cambios else serializador.instance.aprobado_por,
                              aprobado_en=timezone.now() if cambios else serializador.instance.aprobado_en)
            self._bitacora("editar", serializador.instance)

    def _bitacora(self, accion, objeto):
        from aplicaciones.bitacora.models import Entrada
        Entrada.objects.create(
            pyme=self.request.user.pyme, actor_tipo=Entrada.ActorTipo.PERSONA, usuario=self.request.user,
            accion=f"{accion} {self.modelo.__name__.lower()}", referencia=f"{self.modelo.__name__.lower()}:{objeto.pk}",
        )

    @action(detail=True, methods=["post"], url_path="desactivar")
    def desactivar(self, request, pk=None):
        objeto = self.get_object()
        with transaction.atomic():  # el estado y su bitácora, juntos o nada (DT-37)
            objeto.activo = False
            objeto.save(update_fields=["activo"])
            self._bitacora("desactivar", objeto)
        return Response(self.get_serializer(objeto).data)


class ComponenteVista(_CatalogoVista):
    modelo = Componente
    serializer_class = ComponenteSerializador
    roles_por_accion = {
        "list": {Rol.ADMIN, Rol.TECNICO}, "retrieve": {Rol.ADMIN, Rol.TECNICO},
        "create": {Rol.ADMIN}, "update": {Rol.ADMIN}, "partial_update": {Rol.ADMIN}, "desactivar": {Rol.ADMIN},
    }


class RepuestoVista(_CatalogoVista):
    modelo = Repuesto
    serializer_class = RepuestoSerializador
    roles_por_accion = {
        "list": {Rol.ADMIN, Rol.TECNICO}, "retrieve": {Rol.ADMIN, Rol.TECNICO},
        "create": {Rol.ADMIN}, "update": {Rol.ADMIN}, "partial_update": {Rol.ADMIN}, "desactivar": {Rol.ADMIN},
    }


class FichaDeModeloVista(_CatalogoVista):
    """RF-15/RF-16: solo R-01 crea, edita y aprueba; R-04 solo consulta."""

    modelo = FichaDeModelo
    serializer_class = FichaDeModeloSerializador
    roles_por_accion = {
        "list": {Rol.ADMIN, Rol.TECNICO}, "retrieve": {Rol.ADMIN, Rol.TECNICO},
        "create": {Rol.ADMIN}, "update": {Rol.ADMIN}, "partial_update": {Rol.ADMIN}, "desactivar": {Rol.ADMIN},
    }
