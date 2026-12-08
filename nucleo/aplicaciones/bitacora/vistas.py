"""RF-11 y RF-20: la Bitácora es de solo inserción.

R-01 lee la auditoría de su PYME; R-04 lee solo la bitácora de la Máquina que elige.
R-01 y R-04 escriben notas técnicas por Máquina.
"""
from rest_framework import mixins, serializers
from rest_framework.exceptions import NotFound, ValidationError

from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from aplicaciones.activos.models import Maquina

from .models import Entrada


class EntradaSerializador(serializers.ModelSerializer):
    # El queryset por defecto de DRF sería `Maquina.objects.all()`, que PymeManager rechaza (RF-02).
    maquina = serializers.PrimaryKeyRelatedField(queryset=Maquina.objects.none())
    maquina_nombre = serializers.SerializerMethodField()
    actor_nombre = serializers.SerializerMethodField()

    class Meta:
        model = Entrada
        fields = ["id", "maquina", "maquina_nombre", "tipo", "accion", "actor_tipo", "actor_nombre", "referencia", "creado"]
        read_only_fields = ["id", "tipo", "actor_tipo", "actor_nombre", "referencia", "creado"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        pyme = self.context.get("pyme")
        if pyme is not None:
            self.fields["maquina"].queryset = Maquina.objects.de(pyme)

    def get_maquina_nombre(self, entrada):
        return entrada.maquina.nombre if entrada.maquina_id else None

    def get_actor_nombre(self, entrada):
        """Nombre visible del actor; nunca el correo (RNF-06)."""
        if entrada.usuario_id:
            return entrada.usuario.nombre
        return entrada.cuenta_servicio or "Sistema"


class BitacoraVista(mixins.ListModelMixin, mixins.CreateModelMixin, VistaDePyme):
    modelo = Entrada
    serializer_class = EntradaSerializador
    roles_por_accion = {
        "list": {Rol.ADMIN, Rol.TECNICO},
        "create": {Rol.ADMIN, Rol.TECNICO},
    }

    def get_serializer_context(self):
        contexto = super().get_serializer_context()
        contexto["pyme"] = self.request.user.pyme
        return contexto

    def get_queryset(self):
        consulta = super().get_queryset().select_related("maquina", "usuario").order_by("-creado")
        maquina = self.request.query_params.get("maquina")
        if maquina:
            if not maquina.isdigit():
                raise ValidationError({"maquina": "Debe ser un id numérico."})
            if not Maquina.objects.de(self.request.user.pyme).filter(pk=int(maquina)).exists():
                raise NotFound("Esa máquina no existe en tu PYME.")
            consulta = consulta.filter(maquina_id=int(maquina))
        elif self.request.user.rol == Rol.TECNICO:
            raise ValidationError({"maquina": "Elige una máquina para ver su bitácora."})
        tipo = self.request.query_params.get("tipo")
        if tipo:
            consulta = consulta.filter(tipo=tipo)
        return consulta

    def perform_create(self, serializador):
        serializador.save(pyme=self.request.user.pyme, actor_tipo=Entrada.ActorTipo.PERSONA,
                          tipo=Entrada.Tipo.NOTA_TECNICA, usuario=self.request.user, cuenta_servicio="")
