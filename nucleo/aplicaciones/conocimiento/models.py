"""Cola de ingesta de Manuales (ADR 0050). C-03 la posee; C-10 sigue siendo dueño del índice."""
from django.db import models

from nucleo_comun.pyme import PymeManager


class IngestaDeManual(models.Model):
    class Estado(models.TextChoices):
        EN_COLA = "en_cola", "En cola"
        EXTRAYENDO = "extrayendo", "Extrayendo"
        PENDIENTE = "pendiente_de_revision", "Pendiente de revisión"
        APROBADA = "aprobada", "Aprobada"
        RECHAZADA = "rechazada", "Rechazada"
        FALLIDA = "fallida", "Fallida"

    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="ingestas")
    solicitado_por = models.ForeignKey("cuentas.Usuario", on_delete=models.PROTECT, related_name="+")
    url = models.URLField(max_length=500)
    marca = models.CharField(max_length=80)
    modelo = models.CharField(max_length=80)
    estado = models.CharField(max_length=24, choices=Estado.choices, default=Estado.EN_COLA)
    fuente = models.CharField(max_length=120, blank=True, default="")
    markdown = models.TextField(blank=True, default="")
    hash_contenido = models.CharField(max_length=64, blank=True, default="")
    paginas = models.PositiveIntegerField(default=0)
    metadatos = models.JSONField(default=dict, blank=True)
    tareas = models.JSONField(default=list, blank=True)  # S3: candidatas de mantenimiento, editables por R-01
    documento_id = models.PositiveBigIntegerField(null=True, blank=True)
    error_codigo = models.CharField(max_length=48, blank=True, default="")
    error_detalle = models.CharField(max_length=200, blank=True, default="")
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    objects = PymeManager()

    class Meta:
        db_table = "conocimiento_ingestademanual"
        constraints = [
            models.UniqueConstraint(fields=["pyme", "url", "estado"], name="ingesta_unica_por_url_y_estado")
        ]
