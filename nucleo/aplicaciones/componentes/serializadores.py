"""Campos explícitos por rol (API3:2023). `numero_serie` nunca se expone aquí."""
from typing import Any

from rest_framework import serializers

from .models import Componente, FichaDeModelo, Repuesto


class _FichaSerializador(serializers.ModelSerializer[Any]):
    aprobado_por: serializers.PrimaryKeyRelatedField[Any] = serializers.PrimaryKeyRelatedField(read_only=True)
    aprobado_en = serializers.DateTimeField(read_only=True)

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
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


class FichaDeModeloSerializador(_FichaSerializador):
    """Ficha curada de un modelo. `markdown` es derivado y no se acepta del cliente."""

    markdown = serializers.CharField(read_only=True)
    mantenimiento = serializers.ListField(child=serializers.DictField(), required=False)

    class Meta:
        model = FichaDeModelo
        fields = ["id", "nombre", "marca", "modelo", "uso_previsto", "mantenimiento", "markdown",
                  "vigencia_hasta", "activo", "fuente", "url_oficial", "fecha_verificacion",
                  "aprobado", "aprobado_por", "aprobado_en"]

    def validate_uso_previsto(self, valor: Any) -> Any:
        return str(valor)[:2000]

    def validate_mantenimiento(self, valor: Any) -> Any:
        for fila in valor:
            for clave in ("tarea", "como", "cada_cuanto", "fuente"):
                if clave in fila:
                    fila[clave] = str(fila[clave])[:500]
            if not str(fila.get("tarea", "")).strip():
                raise serializers.ValidationError("Cada tarea de mantenimiento necesita un nombre.")
            if not str(fila.get("cada_cuanto", "")).strip():
                raise serializers.ValidationError("Cada tarea necesita indicar cada cuánto se hace.")
            meses = fila.get("meses")
            if meses is not None:
                try:
                    meses = int(meses)
                except (TypeError, ValueError):
                    raise serializers.ValidationError("`meses` debe ser un número entero.") from None
                if meses < 1:
                    raise serializers.ValidationError("`meses` debe ser mayor que cero.")
                fila["meses"] = meses
        return valor
