"""S7 · Feedback humano (ADR 0047). Una persona, un contexto, una opinión."""
from django.db import models

from nucleo_comun.pyme import PymeManager


class Feedback(models.Model):
    class Tipo(models.TextChoices):
        UTILIDAD = "utilidad", "Utilidad del diagnóstico"
        REPUESTO = "repuesto", "Corrección del Repuesto"

    class Valor(models.TextChoices):
        UTIL = "util", "Útil"
        NO_UTIL = "no_util", "No útil"
        CORRECTO = "correcto", "Correcto"
        INCORRECTO = "incorrecto", "Incorrecto"

    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="feedback")
    usuario = models.ForeignKey("cuentas.Usuario", on_delete=models.PROTECT, related_name="+")
    tipo = models.CharField(max_length=16, choices=Tipo.choices)
    referencia_id = models.PositiveBigIntegerField()
    valor = models.CharField(max_length=16, choices=Valor.choices)
    nota = models.TextField(blank=True, default="")
    creado = models.DateTimeField(auto_now_add=True)

    objects = PymeManager()

    class Meta:
        db_table = "feedback_feedback"
        constraints = [models.UniqueConstraint(
            fields=["pyme", "usuario", "tipo", "referencia_id"], name="feedback_unico_por_persona_y_contexto")]
