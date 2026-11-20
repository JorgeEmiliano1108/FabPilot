"""Respuestas de solo lectura para P4 y P5 (RF-06 a RF-09). Campos explícitos: nunca la PYME ni los metadatos internos."""
from rest_framework import serializers

from aplicaciones.ordenes.models import Borrador

from .models import Alerta, Diagnostico, Evidencia


class AlertaSerializador(serializers.ModelSerializer):
    maquina_nombre = serializers.CharField(source="maquina.nombre", read_only=True)
    diagnostico = serializers.SerializerMethodField()
    evidencias = serializers.SerializerMethodField()
    repuesto = serializers.SerializerMethodField()
    borrador_id = serializers.SerializerMethodField()
    dentro_del_limite = serializers.SerializerMethodField()

    class Meta:
        model = Alerta
        fields = ("id", "codigo", "maquina", "maquina_nombre", "puntaje", "umbral", "fecha", "estado",
                  "diagnostico", "evidencias", "repuesto", "cantidad_sugerida", "borrador_id", "dentro_del_limite")
        read_only_fields = fields

    def get_diagnostico(self, alerta):
        d = Diagnostico.objects.de(alerta.pyme).filter(alerta=alerta).first()
        return None if d is None else {"causa_probable": d.causa_probable, "estado": d.estado}

    def get_evidencias(self, alerta):
        return [
            {"id": e.pk, "tipo": e.tipo, "referencia": e.referencia, "detalle": e.detalle}
            for e in Evidencia.objects.de(alerta.pyme).filter(alerta=alerta)
        ]

    def get_repuesto(self, alerta):
        r = alerta.repuesto_sugerido
        if r is None:
            return None
        return {"id": r.pk, "codigo": r.codigo, "nombre": r.nombre, "precio": str(r.precio),
                "cantidad": alerta.cantidad_sugerida}

    def get_borrador_id(self, alerta):
        borrador = Borrador.objects.de(alerta.pyme).filter(alerta=alerta).first()
        return borrador.pk if borrador else None

    def get_dentro_del_limite(self, alerta):
        r = alerta.repuesto_sugerido
        if r is None:
            return True
        return r.precio * alerta.cantidad_sugerida <= alerta.pyme.limite_monto
