"""RF-11 y RF-20: la Bitácora es de solo inserción; R-01 la lee, R-01 y R-04 escriben entradas técnicas."""
from rest_framework import mixins, serializers

from nucleo_comun.roles import Rol
from nucleo_comun.vistas import VistaDePyme

from aplicaciones.activos.models import Maquina

from .models import Entrada


class EntradaSerializador(serializers.ModelSerializer):
    # El queryset por defecto de DRF sería `Maquina.objects.all()`, que PymeManager rechaza (RF-02).
    maquina = serializers.PrimaryKeyRelatedField(queryset=Maquina.objects.none(), required=False)

    class Meta:
        model = Entrada
        fields = ["id", "maquina", "accion", "creado"]
        read_only_fields = ["id", "creado"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        pyme = self.context.get("pyme")
        if pyme is not None:
            self.fields["maquina"].queryset = Maquina.objects.de(pyme)


class BitacoraVista(mixins.ListModelMixin, mixins.CreateModelMixin, VistaDePyme):
    modelo = Entrada
    serializer_class = EntradaSerializador
    roles_por_accion = {
        "list": {Rol.ADMIN},
        "create": {Rol.ADMIN, Rol.TECNICO},
    }

    def get_serializer_context(self):
        contexto = super().get_serializer_context()
        contexto["pyme"] = self.request.user.pyme
        return contexto

    def perform_create(self, serializador):
        serializador.save(pyme=self.request.user.pyme, actor_tipo=Entrada.ActorTipo.PERSONA,
                          usuario=self.request.user, cuenta_servicio="")
