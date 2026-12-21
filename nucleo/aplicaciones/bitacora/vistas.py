"""RF-11 y RF-20: la Bitácora es de solo inserción.

R-01 lee la auditoría de su PYME; R-04 lee solo la bitácora de la Máquina que elige.
R-01 y R-04 escriben notas técnicas por Máquina.
"""
from typing import Any, cast

from django.db.models import QuerySet
from rest_framework import mixins, serializers
from rest_framework.exceptions import NotFound, ValidationError

from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from aplicaciones.activos.models import Maquina
from aplicaciones.cuentas.autenticado import pyme_del_usuario, usuario_de

from .models import Entrada


class EntradaSerializador(serializers.ModelSerializer[Entrada]):
    # El queryset por defecto de DRF sería `Maquina.objects.all()`, que PymeManager rechaza (RF-02).
    maquina = serializers.PrimaryKeyRelatedField(queryset=Maquina.objects.none())
    maquina_nombre = serializers.SerializerMethodField()
    actor_nombre = serializers.SerializerMethodField()

    class Meta:
        model = Entrada
        fields = ["id", "maquina", "maquina_nombre", "tipo", "accion", "actor_tipo", "actor_nombre", "referencia", "creado"]
        read_only_fields = ["id", "tipo", "actor_tipo", "actor_nombre", "referencia", "creado"]

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        pyme = self.context.get("pyme")
        if pyme is not None:
            campo = cast("serializers.PrimaryKeyRelatedField[Maquina]", self.fields["maquina"])
            campo.queryset = Maquina.objects.de(pyme)

    def get_maquina_nombre(self, entrada: Entrada) -> str | None:
        maquina = entrada.maquina
        return maquina.nombre if maquina else None

    def get_actor_nombre(self, entrada: Entrada) -> str:
        """Nombre visible del actor; nunca el correo (RNF-06)."""
        usuario = entrada.usuario
        if usuario:
            return usuario.nombre
        return entrada.cuenta_servicio or "Sistema"


class BitacoraVista(mixins.ListModelMixin, mixins.CreateModelMixin, VistaDePyme):
    modelo = Entrada
    serializer_class = EntradaSerializador
    roles_por_accion = {
        "list": {Rol.ADMIN, Rol.TECNICO},
        "create": {Rol.ADMIN, Rol.TECNICO},
    }

    def get_serializer_context(self) -> dict[str, Any]:
        contexto = dict(super().get_serializer_context())
        contexto["pyme"] = pyme_del_usuario(self.request)
        return contexto

    def get_queryset(self) -> QuerySet[Entrada]:
        consulta = super().get_queryset().select_related("maquina", "usuario").order_by("-creado")
        maquina = self.request.query_params.get("maquina")
        if maquina:
            if not maquina.isdigit():
                raise ValidationError({"maquina": "Debe ser un id numérico."})
            if not Maquina.objects.de(pyme_del_usuario(self.request)).filter(pk=int(maquina)).exists():
                raise NotFound("Esa máquina no existe en tu PYME.")
            consulta = consulta.filter(maquina_id=int(maquina))
        elif usuario_de(self.request).rol == Rol.TECNICO:
            raise ValidationError({"maquina": "Elige una máquina para ver su bitácora."})
        tipo = self.request.query_params.get("tipo")
        if tipo:
            consulta = consulta.filter(tipo=tipo)
        return consulta

    def perform_create(self, serializador: serializers.BaseSerializer[Entrada]) -> None:
        serializador.save(pyme=pyme_del_usuario(self.request), actor_tipo=Entrada.ActorTipo.PERSONA,
                          tipo=Entrada.Tipo.NOTA_TECNICA, usuario=usuario_de(self.request), cuenta_servicio="")
