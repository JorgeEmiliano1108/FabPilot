"""Componentes y Repuestos del catálogo de la PYME (RF-15, RF-23, ADR 0030/0034).

Un Componente nace del catálogo semilla y solo entra al diagnóstico cuando el
Administrador (R-01) lo aprueba. El borrado es lógico (`activo=false`) para no romper
la trazabilidad: las decisiones y la bitácora siguen apuntando al mismo objeto.
"""
from typing import Any

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from nucleo_comun.pyme import PymeManager

from .render import render_ficha_de_modelo


class DatosDeFicha(models.Model):
    """Campos compartidos por cualquier entrada del catálogo semilla."""

    fuente = models.CharField(max_length=200, blank=True)
    url_oficial = models.URLField(max_length=500, blank=True)
    fecha_verificacion = models.DateField(null=True, blank=True)
    aprobado = models.BooleanField(default=False)
    aprobado_por = models.ForeignKey("cuentas.Usuario", on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    aprobado_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def clean(self) -> None:
        if self.aprobado and not (self.fuente and self.url_oficial and self.fecha_verificacion):
            raise ValidationError("Una ficha aprobada debe tener fuente, URL oficial y fecha de verificación.")
        if self.fecha_verificacion and self.fecha_verificacion > timezone.localdate():
            raise ValidationError({"fecha_verificacion": "La fecha de verificación no puede ser futura."})


class Componente(DatosDeFicha):
    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="componentes")
    nombre = models.CharField(max_length=150)
    tipo = models.CharField(max_length=80)
    activo = models.BooleanField(default=True)

    objects = PymeManager()

    class Meta:
        db_table = "componentes_componente"
        constraints = [models.UniqueConstraint(fields=["pyme", "nombre"], name="componente_nombre_unico_por_pyme")]

    def __str__(self) -> str:
        return self.nombre


class Repuesto(DatosDeFicha):
    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="repuestos")
    nombre = models.CharField(max_length=150)
    precio = models.DecimalField(max_digits=12, decimal_places=2)
    activo = models.BooleanField(default=True)

    objects = PymeManager()

    class Meta:
        db_table = "componentes_repuesto"
        constraints = [models.UniqueConstraint(fields=["pyme", "nombre"], name="repuesto_nombre_unico_por_pyme")]

    def __str__(self) -> str:
        return self.nombre


class FichaDeModelo(DatosDeFicha):
    """RF-15/RF-16 (ADR 0030): conocimiento curado y aprobado de un modelo de Máquina.

    No es scraping: la carga la hace R-01 desde un manual o catálogo. Solo las
    fichas aprobadas llegan al Asistente de IA. `mantenimiento` es una lista de
    objetos con `tarea`, `como`, `cada_cuanto`, `meses` opcional y `fuente`.
    """

    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="fichas_modelo")
    nombre = models.CharField(max_length=150, blank=True)
    marca = models.CharField(max_length=80)
    modelo = models.CharField(max_length=80)
    uso_previsto = models.TextField(blank=True)
    mantenimiento = models.JSONField(default=list, blank=True)
    markdown = models.TextField(blank=True, editable=False)
    vigencia_hasta = models.DateField(null=True, blank=True)
    activo = models.BooleanField(default=True)

    objects = PymeManager()

    class Meta:
        db_table = "componentes_fichademodelo"
        constraints = [models.UniqueConstraint(fields=["pyme", "marca", "modelo"], name="ficha_modelo_unica_por_pyme")]

    def __str__(self) -> str:
        return self.nombre or f"{self.marca} {self.modelo}".strip()

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.markdown = render_ficha_de_modelo(self)
        super().save(*args, **kwargs)
