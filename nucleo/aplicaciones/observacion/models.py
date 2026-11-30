"""Bitácora del Vigilante de la aplicación (R-05). No pertenece a ninguna PYME."""
from django.conf import settings
from django.db import models


class InmutableError(Exception):
    """La bitácora de plataforma es de solo inserción."""


class EventoDeComponente(models.Model):
    """Últimos estados y eventos de la plataforma. Retención corta y sin datos personales."""

    componente = models.CharField(max_length=40)
    nivel = models.CharField(max_length=10, default="info")
    mensaje = models.CharField(max_length=200)
    solicitud = models.CharField(max_length=64, blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "observacion_evento_componente"
        ordering = ["-creado"]


class EntradaDePlataforma(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    accion = models.CharField(max_length=120)
    referencia = models.CharField(max_length=64, blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "observacion_entrada_plataforma"
        ordering = ["-creado"]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise InmutableError("La bitácora de plataforma no admite cambios.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise InmutableError("La bitácora de plataforma no admite borrados.")
