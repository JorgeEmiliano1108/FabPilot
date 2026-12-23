"""F2.4 · Ciclo de aprobación de un Manual. Solo R-04 puede crear, aprobar o rechazar."""
from typing import Any

from django.db import transaction
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response

from aplicaciones.cuentas.autenticado import pyme_del_usuario, pyme_id_del_usuario, usuario_de
from nucleo_comun.roles import Rol
from nucleo_comun.permisos import RolPermitido

from . import repositorio, servicio
from .models import IngestaDeManual


def _documento_id(pk: str | None) -> int:
    """El id de la URL es dato del cliente: no numérico es 404, no un 500 (DT-103)."""
    try:
        return int(pk or "")  # sin id (None) y no numérico son lo mismo: 404
    except (TypeError, ValueError):
        raise NotFound("Ese Manual no existe en tu PYME.") from None


class ManualSerializador(serializers.Serializer[Any]):
    marca = serializers.CharField(max_length=80)
    modelo = serializers.CharField(max_length=80)
    fuente = serializers.CharField(max_length=120)
    url = serializers.CharField(max_length=500)
    hash_contenido = serializers.CharField(max_length=64)
    markdown = serializers.CharField(max_length=20000)


class ManualVista(viewsets.GenericViewSet[Any]):
    permission_classes = [RolPermitido]
    roles_por_accion = {
        "list": {Rol.TECNICO}, "retrieve": {Rol.TECNICO}, "create": {Rol.TECNICO},
        "aprobar": {Rol.TECNICO}, "rechazar": {Rol.TECNICO},
    }

    def _bitacora(self, request: Request, accion: str, documento_id: int) -> None:
        from aplicaciones.bitacora.models import Entrada

        Entrada.objects.create(
            pyme=pyme_del_usuario(request), actor_tipo=Entrada.ActorTipo.PERSONA, usuario=usuario_de(request),
            accion=f"{accion} manual", referencia=f"manual:{documento_id}",
        )

    def list(self, request: Request) -> Response:
        return Response(repositorio.listar(pyme_id=pyme_id_del_usuario(request)))

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        documento = repositorio.obtener(pyme_id=pyme_id_del_usuario(request), documento_id=_documento_id(pk))
        if documento is None:
            raise NotFound("Ese Manual no existe en tu PYME.")
        return Response(documento)

    @transaction.atomic
    def create(self, request: Request) -> Response:
        esquema = ManualSerializador(data=request.data)
        esquema.is_valid(raise_exception=True)
        datos = esquema.validated_data
        documento_id = repositorio.crear_documento(
            pyme_id=pyme_id_del_usuario(request), marca=datos["marca"], modelo=datos["modelo"],
            fuente=datos["fuente"], url=datos["url"], hash_contenido=datos["hash_contenido"],
            markdown=datos["markdown"],
        )
        self._bitacora(request, "crear", documento_id)
        return Response({"id": documento_id}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="aprobar")
    @transaction.atomic
    def aprobar(self, request: Request, pk: str | None = None) -> Response:
        documento_id = _documento_id(pk)
        self._bitacora(request, "aprobar", documento_id)
        # S3: un Manual que viene de una Ingesta solo inyecta las tareas que R-04 confirmó.
        ingesta = (IngestaDeManual.objects.de(pyme_del_usuario(request))
                   .filter(documento_id=documento_id, estado=IngestaDeManual.Estado.PENDIENTE).first())
        if ingesta is not None:
            servicio.aplicar_tareas_confirmadas(ingesta)
            ingesta.estado = IngestaDeManual.Estado.APROBADA
            ingesta.save(update_fields=["estado", "actualizado_en"])
            from aplicaciones.bitacora.models import Entrada
            Entrada.objects.create(
                pyme=pyme_del_usuario(request), actor_tipo=Entrada.ActorTipo.PERSONA, usuario=usuario_de(request),
                accion="aprobar tareas de ingesta", referencia=f"ingesta:{ingesta.pk}",
            )
        # C-10 va al final: no se puede deshacer, y si falla o no tiene el Manual se revierte todo lo anterior.
        if not repositorio.aprobar(pyme_id=pyme_id_del_usuario(request), documento_id=documento_id):
            raise NotFound("Ese Manual no existe en tu PYME.")
        return Response({"id": documento_id, "aprobado": True})

    @action(detail=True, methods=["post"], url_path="rechazar")
    @transaction.atomic
    def rechazar(self, request: Request, pk: str | None = None) -> Response:
        documento_id = _documento_id(pk)
        self._bitacora(request, "rechazar", documento_id)
        if not repositorio.rechazar(pyme_id=pyme_id_del_usuario(request), documento_id=documento_id):
            raise NotFound("Ese Manual no existe en tu PYME.")
        return Response({"id": documento_id, "aprobado": False})
