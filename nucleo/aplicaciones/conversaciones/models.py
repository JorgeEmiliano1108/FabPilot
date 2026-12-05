"""S5 · Conversación con el Asistente (ADR 0052). C-03 persiste; C-04 solo lee."""
from django.db import models

from nucleo_comun.pyme import PymeManager


class Conversacion(models.Model):
    class Estado(models.TextChoices):
        EN_PROCESO = "en_proceso", "En proceso"
        COMPLETO = "completo", "Completo"
        INCOMPLETO = "incompleto", "Incompleto"
        CERRADA = "cerrada", "Cerrada"

    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="conversaciones")
    usuario = models.ForeignKey("cuentas.Usuario", on_delete=models.PROTECT, related_name="+")
    contexto_tipo = models.CharField(max_length=24)
    contexto_id = models.PositiveBigIntegerField()
    estado = models.CharField(max_length=24, choices=Estado.choices, default=Estado.EN_PROCESO)
    traza_id = models.CharField(max_length=64, blank=True, default="")
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    objects = PymeManager()

    class Meta:
        db_table = "conversaciones_conversacion"


class MensajeDeConversacion(models.Model):
    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="mensajes_de_conversacion")
    conversacion = models.ForeignKey(Conversacion, on_delete=models.PROTECT, related_name="mensajes")
    rol = models.CharField(max_length=16)  # persona | asistente
    contenido = models.TextField(blank=True, default="")
    estado = models.CharField(max_length=24, default="en_proceso")
    citas = models.JSONField(default=list, blank=True)
    traza_id = models.CharField(max_length=64, blank=True, default="")
    creado_en = models.DateTimeField(auto_now_add=True)

    objects = PymeManager()

    class Meta:
        db_table = "conversaciones_mensaje"
