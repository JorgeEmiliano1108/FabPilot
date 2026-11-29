from rest_framework import serializers

from .models import Alerta, Diagnostico, Evidencia


class AlertaInternaSerializador(serializers.Serializer):
    """API interna: C-05 propone el puntaje; PYME y umbral los fija el núcleo."""

    maquina_id = serializers.IntegerField(min_value=1)
    puntaje = serializers.FloatField(min_value=0, max_value=1)
    umbral = serializers.FloatField(required=False)  # se acepta pero nunca se usa


class DiagnosticoSerializador(serializers.ModelSerializer):
    # RF-07: la Evidencia se cita por ID y viaja con el Diagnóstico (no como sub-recurso).
    evidencia = serializers.SerializerMethodField()

    class Meta:
        model = Diagnostico
        fields = ["id", "alerta", "estado", "causa_probable", "traza_id", "evidencia", "creado_en"]
        read_only_fields = fields

    def get_evidencia(self, objeto):
        return list(Evidencia.objects.de(objeto.pyme).filter(diagnostico=objeto).values_list("referencia", flat=True))


class AlertaSerializador(serializers.ModelSerializer):
    diagnostico = DiagnosticoSerializador(read_only=True)
    # UX-02: la app muestra el nombre de la Máquina, no su identificador. Viene de la FK, nunca del cliente.
    maquina_nombre = serializers.CharField(source="maquina.nombre", read_only=True)

    class Meta:
        model = Alerta
        fields = ["id", "maquina", "maquina_nombre", "puntaje", "umbral", "creada_en", "diagnostico"]
        read_only_fields = fields
