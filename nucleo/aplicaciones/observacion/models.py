"""Bitácora del Administrador de la aplicación (R-05). No pertenece a ninguna PYME."""
from typing import Any, NoReturn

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


class RegistroDeSistema(models.Model):
    """Log técnico ya enmascarado. Sin PYME, sin máquina, sin personas: R-05 puede leerlo (ADR 0042)."""

    class Nivel(models.TextChoices):
        INFO = "info", "Info"
        AVISO = "aviso", "Aviso"
        ERROR = "error", "Error"
        CRITICO = "critico", "Crítico"

    creado = models.DateTimeField(auto_now_add=True)
    nivel = models.CharField(max_length=10, choices=Nivel.choices, default=Nivel.INFO)
    componente = models.CharField(max_length=40)
    evento = models.CharField(max_length=64, blank=True)
    mensaje = models.CharField(max_length=500)
    solicitud = models.CharField(max_length=64, blank=True)
    traza_id = models.CharField(max_length=64, blank=True)

    class Meta:
        db_table = "observacion_registro_sistema"
        ordering = ["-creado"]
        indexes = [
            models.Index(fields=["-creado"], name="obs_log_creado_idx"),
            models.Index(fields=["componente", "-creado"], name="obs_log_comp_creado_idx"),
            models.Index(fields=["solicitud"], name="obs_log_solicitud_idx"),
        ]

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk is not None:
            raise InmutableError("El registro de logs no admite cambios.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> NoReturn:
        raise InmutableError("El registro de logs no se borra desde el servicio.")


class EntradaDePlataforma(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    accion = models.CharField(max_length=120)
    referencia = models.CharField(max_length=64, blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "observacion_entrada_plataforma"
        ordering = ["-creado"]

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk is not None:
            raise InmutableError("La bitácora de plataforma no admite cambios.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> NoReturn:
        raise InmutableError("La bitácora de plataforma no admite borrados.")
