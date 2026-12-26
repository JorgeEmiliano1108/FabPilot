from functools import cached_property
from typing import Any

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from aplicaciones.componentes.models import FichaDeModelo

from .evidencia import detalles_de
from .models import Alerta, Diagnostico


class AlertaInternaSerializador(serializers.Serializer[Any]):
    """API interna: C-05 propone el puntaje; PYME y umbral los fija el núcleo."""

    maquina_id = serializers.IntegerField(min_value=1)
    puntaje = serializers.FloatField(min_value=0, max_value=1)
    umbral = serializers.FloatField(required=False)  # se acepta pero nunca se usa


class EvidenciaResumenSerializador(serializers.Serializer[Any]):
    referencia = serializers.CharField()
    tipo = serializers.CharField()
    resumen = serializers.CharField()
    fecha = serializers.CharField()
    fuente = serializers.CharField()
    pagina = serializers.IntegerField(allow_null=True)


class DiagnosticoSerializador(serializers.ModelSerializer[Diagnostico]):
    # Exige la Evidencia precargada (`vistas._evidencia`): sin ella `PymeManager` lanza, nunca consulta por fila.
    # RF-07: la Evidencia se cita por ID y viaja con el Diagnóstico (no como sub-recurso).
    evidencia = serializers.SerializerMethodField()
    # S11: campo aditivo; `evidencia` no cambia para no romper contrato ni trazabilidad.
    evidencia_detalle = serializers.SerializerMethodField()

    class Meta:
        model = Diagnostico
        fields = ["id", "alerta", "estado", "etapa", "causa_probable", "traza_id", "evidencia", "evidencia_detalle", "creado_en"]
        read_only_fields = fields

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_evidencia(self, objeto: Any) -> Any:
        return [e.referencia for e in objeto.evidencia_set.all()]

    @extend_schema_field(EvidenciaResumenSerializador(many=True))
    def get_evidencia_detalle(self, objeto: Any) -> Any:
        return detalles_de(objeto.evidencia_set.all())


class FichaDeModeloResumenSerializador(serializers.Serializer[Any]):
    """Ficha aprobada que la app muestra como conocimiento de la Máquina."""

    id = serializers.IntegerField()
    nombre = serializers.CharField()
    marca = serializers.CharField()
    modelo = serializers.CharField()
    uso_previsto = serializers.CharField()
    mantenimiento = serializers.ListField(child=serializers.DictField())
    markdown = serializers.CharField()


class AlertaSerializador(serializers.ModelSerializer[Alerta]):
    diagnostico = DiagnosticoSerializador(read_only=True)
    # UX-02: la app muestra el nombre de la Máquina, no su identificador. Viene de la FK, nunca del cliente.
    maquina_nombre = serializers.CharField(source="maquina.nombre", read_only=True)
    ficha = serializers.SerializerMethodField()

    class Meta:
        model = Alerta
        fields = ["id", "maquina", "maquina_nombre", "puntaje", "umbral", "creada_en", "diagnostico", "ficha"]
        read_only_fields = fields

    @cached_property
    def _fichas(self) -> dict[int, dict[tuple[str, str], FichaDeModelo]]:
        return {}

    def _ficha_de(self, pyme_id: int, marca: str, modelo: str) -> FichaDeModelo | None:
        """Las Fichas aprobadas se leen una vez por PYME y petición; gana la de verificación más reciente."""
        if pyme_id not in self._fichas:
            aprobadas = (FichaDeModelo.objects.de(pyme_id).filter(aprobado=True, activo=True)
                         .order_by("-fecha_verificacion", "-pk"))
            fichas = self._fichas[pyme_id] = {}
            for ficha in aprobadas:
                fichas.setdefault((ficha.marca.upper(), ficha.modelo.upper()), ficha)
        return self._fichas[pyme_id].get((marca.upper(), modelo.upper()))

    @extend_schema_field({"type": "object", "nullable": True, "additionalProperties": True})
    def get_ficha(self, objeto: Any) -> Any:
        maquina = objeto.maquina
        ficha = self._ficha_de(objeto.pyme_id, maquina.marca, maquina.modelo)
        if ficha is None:
            return None
        from aplicaciones.componentes.render import fecha_proxima, render_ficha_de_maquina
        datos = FichaDeModeloResumenSerializador(ficha).data
        datos["mantenimiento"] = [
            {**fila, "proxima": fecha_proxima(maquina.fecha_compra, fila.get("meses"))}
            for fila in datos["mantenimiento"]
        ]
        datos["markdown"] = render_ficha_de_maquina(ficha, maquina)
        return datos
