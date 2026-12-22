"""RF-35: Buzón de recomendaciones sobre la app (ADR 0064). Lo que se guarda ya viene enmascarado."""
from django.db import models

from nucleo_comun.pyme import PymeManager

LARGO_MAXIMO = 1000  # [Supuesto] un par de párrafos; acota el abuso (API4:2023)


class Recomendacion(models.Model):
    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="recomendaciones")
    usuario = models.ForeignKey("cuentas.Usuario", on_delete=models.PROTECT, related_name="+")
    rol = models.CharField(max_length=4)  # el que tenía al escribir
    texto = models.CharField(max_length=LARGO_MAXIMO)
    creado = models.DateTimeField(auto_now_add=True)

    objects = PymeManager()

    class Meta:
        db_table = "buzon_recomendacion"
        ordering = ["-creado", "-pk"]
