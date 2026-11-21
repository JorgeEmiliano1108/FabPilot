"""Notificaciones dentro de la app (RF-12, DESIGN.md P7).

Solo llevan un título sin datos sensibles y una referencia a la alerta o al borrador que las originó. Los metadatos mínimos son los de
ADR 0016 y el gestor obligatorio por PYME evita el acceso cruzado (P-S02). El destinatario debe pertenecer a la PYME: Django no permite una
`CheckConstraint` sobre un campo de otra tabla, así que se valida al crear (F-8) y el gestor filtra por `pyme` en cada lectura.
"""
from django.db import models

from nucleo_comun.metadatos import MetadatosDeOperacion, restriccion_de_tipo_de_creador
from nucleo_comun.pyme import PymeManager


class Notificacion(MetadatosDeOperacion):
    class Tipo(models.TextChoices):
        ALERTA = "alerta", "Alerta nueva"
        BORRADOR = "borrador", "Borrador pendiente"

    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="+")
    usuario = models.ForeignKey("cuentas.Usuario", on_delete=models.PROTECT, related_name="notificaciones")
    tipo = models.CharField(max_length=9, choices=Tipo.choices)
    titulo = models.CharField(max_length=150)
    leida = models.BooleanField(default=False)
    leida_en = models.DateTimeField(null=True, blank=True)
    alerta = models.ForeignKey("alertas.Alerta", null=True, blank=True, on_delete=models.CASCADE, related_name="notificaciones")
    borrador = models.ForeignKey("ordenes.Borrador", null=True, blank=True, on_delete=models.CASCADE, related_name="notificaciones")

    objects = PymeManager()

    class Meta:
        db_table = "notificaciones_notificacion"
        ordering = ["-creado_en", "-id"]
        indexes = [models.Index(fields=["usuario", "leida"], name="notif_usuario_leida_idx")]
        constraints = [
            restriccion_de_tipo_de_creador("notificacion_creado_por_tipo_valido"),
            models.CheckConstraint(condition=models.Q(titulo__gt=""), name="notificacion_titulo_no_vacio"),
            models.CheckConstraint(
                condition=(models.Q(alerta__isnull=True, borrador__isnull=False) | models.Q(alerta__isnull=False, borrador__isnull=True)),
                name="notificacion_referencia_unica",
            ),
            models.CheckConstraint(condition=models.Q(tipo__in=["alerta", "borrador"]), name="notificacion_tipo_valido"),
            models.CheckConstraint(
                condition=models.Q(alerta__isnull=True) | models.Q(tipo="alerta"),
                name="notificacion_tipo_alerta_coherente",
            ),
            models.CheckConstraint(
                condition=models.Q(borrador__isnull=True) | models.Q(tipo="borrador"),
                name="notificacion_tipo_borrador_coherente",
            ),
        ]
