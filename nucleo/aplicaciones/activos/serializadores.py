from rest_framework import serializers

from .models import Maquina


class MaquinaSerializador(serializers.ModelSerializer):
    """Lista explícita de campos, solo lectura (API3:2023, RF-03: el umbral es solo lectura en la app)."""

    alerta_activa = serializers.SerializerMethodField()

    class Meta:
        model = Maquina
        fields = ["id", "nombre", "tipo", "fabricante", "modelo", "umbral", "puntaje_riesgo", "alerta_activa"]
        read_only_fields = fields

    def get_alerta_activa(self, maquina):
        from aplicaciones.alertas.models import Alerta   # import local: evita el ciclo al cargar las apps

        alerta = Alerta.objects.de(maquina.pyme).filter(maquina=maquina).first()
        return alerta.pk if alerta else None
