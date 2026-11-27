"""Campos explícitos por rol (API3:2023). `numero_serie` nunca se expone aquí."""
from rest_framework import serializers

from .models import Componente, Repuesto


class _FichaSerializador(serializers.ModelSerializer):
    aprobado_por = serializers.PrimaryKeyRelatedField(read_only=True)
    aprobado_en = serializers.DateTimeField(read_only=True)

    def validate(self, datos):
        instance = self.instance
        fuente = datos.get("fuente", getattr(instance, "fuente", ""))
        url = datos.get("url_oficial", getattr(instance, "url_oficial", ""))
        fecha = datos.get("fecha_verificacion", getattr(instance, "fecha_verificacion", None))
        aprobado = datos.get("aprobado", getattr(instance, "aprobado", False))
        if aprobado and not (fuente and url and fecha):
            raise serializers.ValidationError("Una ficha aprobada necesita fuente, URL oficial y fecha de verificación.")
        return datos


class ComponenteSerializador(_FichaSerializador):
    class Meta:
        model = Componente
        fields = ["id", "nombre", "tipo", "activo", "fuente", "url_oficial", "fecha_verificacion",
                  "aprobado", "aprobado_por", "aprobado_en"]


class RepuestoSerializador(_FichaSerializador):
    class Meta:
        model = Repuesto
        fields = ["id", "nombre", "precio", "activo", "fuente", "url_oficial", "fecha_verificacion",
                  "aprobado", "aprobado_por", "aprobado_en"]
