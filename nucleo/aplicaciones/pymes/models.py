from django.db import models


class Pyme(models.Model):
    nombre = models.CharField(max_length=200, unique=True)
    # RF-08: límite de monto de la PYME para un borrador (Plan, Tabla 7).
    limite_monto = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "pymes_pyme"

    def __str__(self) -> str:
        return self.nombre
