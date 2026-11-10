"""Metadatos mínimos de todo registro de operación (ADR 0016, D-22): a qué PYME pertenece y quién lo creó y cuándo. Los modelos de operación
(borradores, aprobaciones y, en v0.2, alertas y diagnósticos) heredan de aquí para no repetirlos ni nombrarlos distinto."""
from django.db import models

from .pyme import PymeManager

TIPOS_DE_CREADOR = ("persona", "cuenta_de_servicio", "dispositivo")


class MetadatosDeOperacion(models.Model):
    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="+")
    # `creado_por` identifica a quien creó el registro según su tipo: el id del usuario, la cuenta de servicio (SA-02) o el id del dispositivo.
    creado_por_tipo = models.CharField(max_length=18, choices=[(t, t) for t in TIPOS_DE_CREADOR])
    creado_por = models.CharField(max_length=64)
    creado_en = models.DateTimeField(auto_now_add=True)

    objects = PymeManager()

    class Meta:
        abstract = True


def restriccion_de_tipo_de_creador(nombre: str) -> models.CheckConstraint:
    """La base rechaza un tipo de creador fuera de la lista aunque se escriba sin pasar por el ORM."""
    return models.CheckConstraint(condition=models.Q(creado_por_tipo__in=TIPOS_DE_CREADOR), name=nombre)
