"""Notificaciones de la PYME (alertas, mantenimiento y borradores).

No hay borrado físico: la única escritura permitida desde la API es marcar `leida`.
Toda consulta pasa por `PymeManager`; ningún serializador expone la PYME ni su ID.
"""
from django.db import models

from nucleo_comun.pyme import PymeManager


class Notificacion(models.Model):
    class Tipo(models.TextChoices):
        ALERTA = "alerta", "Alerta"
        MANTENIMIENTO = "mantenimiento", "Mantenimiento"
        BORRADOR = "borrador", "Borrador"

    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="notificaciones")
    tipo = models.CharField(max_length=16, choices=Tipo.choices)
    titulo = models.CharField(max_length=200)
    cuerpo = models.TextField()
    leida = models.BooleanField(default=False)
    creado = models.DateTimeField(auto_now_add=True)
    # Referencia interna al objeto que originó la nota (p. ej. `maquina:12:2026-11-27`). No se expone en la API.
    referencia_id = models.CharField(max_length=80, blank=True, default="")

    objects = PymeManager()

    class Meta:
        db_table = "notificaciones_notificacion"

    def __str__(self) -> str:
        return self.titulo
