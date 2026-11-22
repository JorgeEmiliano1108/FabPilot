"""Petición de C-05 a `POST /api/interno/v1/alertas/` (F-2). Solo campos explícitos; el `umbral` del cuerpo se ignora:
lo fija el núcleo desde la máquina (RF-03).
"""
from rest_framework import serializers


class CrearAlertaSerializador(serializers.Serializer):
    maquina_id = serializers.IntegerField()
    puntaje = serializers.DecimalField(max_digits=3, decimal_places=2, min_value=0, max_value=1)
    modelo_version = serializers.CharField(max_length=64, required=False, default="", allow_blank=True)
    huella_datos = serializers.CharField(max_length=64, required=False, default="", allow_blank=True)
    lecturas_ids = serializers.ListField(child=serializers.CharField(max_length=40), required=False, default=list)
    traza_id = serializers.CharField(max_length=64, required=False, default="", allow_blank=True)
