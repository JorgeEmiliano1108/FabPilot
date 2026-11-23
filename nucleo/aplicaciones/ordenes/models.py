"""Borradores de orden de compra y su decisión (RF-09, DT-18; ADR 0016, D-22 a D-27).

Un `Borrador` lo crea la cuenta de servicio SA-02 por T-05 (v0.2) y solo una persona autorizada lo decide. La decisión es una `Aprobacion` (aprobada o
rechazada), una sola por borrador. Las reglas están en la base como restricciones: aunque un código se salte el ORM, la base las impone (DT-37, DT-38).
D-24: en el demo existen Alerta y Repuesto, así que el Borrador tiene FK nulas a ambos (null=True) para conservar los creados sin ellos."""
from django.db import models

from nucleo_comun.metadatos import MetadatosDeOperacion, restriccion_de_tipo_de_creador

from .estados import RESULTADOS, Estado


class Borrador(MetadatosDeOperacion):
    maquina = models.ForeignKey("activos.Maquina", on_delete=models.PROTECT, related_name="+")
    # D-24: en la demo ya existen alertas y repuestos; `null` conserva los borradores creados sin ellos.
    alerta = models.ForeignKey("alertas.Alerta", null=True, blank=True, on_delete=models.PROTECT, related_name="borradores")
    repuesto = models.ForeignKey("alertas.Repuesto", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    descripcion = models.CharField(max_length=200)
    cantidad = models.PositiveIntegerField()
    monto = models.DecimalField(max_digits=12, decimal_places=2)      # mismo tamaño que Pyme.limite_monto
    estado = models.CharField(max_length=9, choices=[(e.value, e.value) for e in Estado], default=Estado.PENDIENTE.value)
    editado = models.BooleanField(default=False)                       # O-04: % de aprobados sin edición

    class Meta:
        db_table = "ordenes_borrador"
        constraints = [
            restriccion_de_tipo_de_creador("borrador_creado_por_tipo_valido"),
            models.CheckConstraint(condition=models.Q(estado__in=[e.value for e in Estado]), name="borrador_estado_valido"),
            models.CheckConstraint(condition=models.Q(cantidad__gt=0), name="borrador_cantidad_positiva"),
            models.CheckConstraint(condition=models.Q(monto__gte=0), name="borrador_monto_no_negativo"),
        ]

    def __str__(self):
        return f"Borrador {self.pk}: {self.descripcion} ({self.estado})"


class Aprobacion(MetadatosDeOperacion):
    """La decisión sobre un borrador. `creado_por` es quien decidió (una persona); `pyme` debe ser la del borrador (lo fija el caso de uso, S4)."""

    borrador = models.OneToOneField(Borrador, on_delete=models.PROTECT, related_name="aprobacion")   # único: una decisión por borrador
    resultado = models.CharField(max_length=9, choices=[(e.value, e.value) for e in RESULTADOS])

    class Meta:
        db_table = "ordenes_aprobacion"
        constraints = [
            restriccion_de_tipo_de_creador("aprobacion_creado_por_tipo_valido"),
            models.CheckConstraint(condition=models.Q(resultado__in=[e.value for e in RESULTADOS]), name="aprobacion_resultado_valido"),
        ]
