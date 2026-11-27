from django.db import models

from nucleo_comun.pyme import PymeManager


class InmutableError(Exception):
    """La bitácora es de solo inserción (RF-11)."""


class Entrada(models.Model):
    class ActorTipo(models.TextChoices):
        PERSONA = "persona", "Persona"
        AGENTE = "agente", "Agente"

    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="bitacora")
    actor_tipo = models.CharField(max_length=7, choices=ActorTipo.choices)
    usuario = models.ForeignKey("cuentas.Usuario", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    cuenta_servicio = models.CharField(max_length=5, blank=True)  # p. ej. SA-02
    # RF-20: la bitácora técnica del Técnico se escribe por máquina. Nullable para las entradas de servicio/agente.
    maquina = models.ForeignKey("activos.Maquina", on_delete=models.PROTECT, null=True, blank=True, related_name="bitacora")
    accion = models.CharField(max_length=120)
    traza_id = models.CharField(max_length=64, blank=True)  # ID de traza en LangSmith (RF-11)
    referencia = models.CharField(max_length=64, blank=True)  # objeto afectado, por ejemplo `borrador:12` (D-26)
    creado = models.DateTimeField(auto_now_add=True)

    objects = PymeManager()

    class Meta:
        db_table = "bitacora_entrada"

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise InmutableError("La bitácora no admite modificar entradas.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise InmutableError("La bitácora no admite borrar entradas.")
