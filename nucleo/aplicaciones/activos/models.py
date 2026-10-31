from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from nucleo_comun.pyme import PymeManager


class Maquina(models.Model):
    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="maquinas")
    nombre = models.CharField(max_length=150)
    # RF-03: umbral entre 0 y 1; solo lectura en la app.
    umbral = models.DecimalField(max_digits=3, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(1)])

    objects = PymeManager()

    class Meta:
        db_table = "activos_maquina"
        constraints = [
            models.CheckConstraint(condition=models.Q(umbral__gte=0, umbral__lte=1), name="maquina_umbral_0_1"),
            models.UniqueConstraint(fields=["pyme", "nombre"], name="maquina_nombre_unico_por_pyme"),
        ]

    def __str__(self):
        return self.nombre
