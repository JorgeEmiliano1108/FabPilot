from django.db import models


class Pyme(models.Model):
    nombre = models.CharField(max_length=200, unique=True)
    # RF-08: límite de monto de la PYME para un borrador (Plan, Tabla 7).
    limite_monto = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # sin uso desde ADR 0069; no se borran datos
    # DT-42 (SI-06): con fecha, la PYME está cortada por un incidente. Se pone y se quita con `manage.py aislar_pyme`.
    aislada_desde = models.DateTimeField(null=True, blank=True)

    # DT-143 (RF-36): cuántas Máquinas puede tener y hasta cuándo dar de alta. Sin fecha no vence.
    limite_maquinas = models.PositiveIntegerField(default=5, db_default=5)
    licencia_vence = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "pymes_pyme"

    def __str__(self) -> str:
        return self.nombre
