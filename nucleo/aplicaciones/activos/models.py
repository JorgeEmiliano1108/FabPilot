from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from nucleo_comun.pyme import PymeManager

# ADR 0062: en Modo Básico la app no pide umbral. El servidor lo fija; sigue siendo solo lectura (RF-03).
UMBRAL_POR_DEFECTO = Decimal("0.70")


class Maquina(models.Model):
    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="maquinas")
    nombre = models.CharField(max_length=150)
    # RF-03: umbral entre 0 y 1; solo lectura en la app.
    umbral = models.DecimalField(max_digits=3, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(1)])
    # RF-06/ADR 0032: metadatos de la ficha. Entran al diagnóstico como Evidencia citada;
    # numero_serie se enmascara antes de enviar nada al proveedor de lenguaje.
    numero_serie = models.CharField(max_length=80, blank=True, null=True)
    marca = models.CharField(max_length=80, blank=True, default="")
    modelo = models.CharField(max_length=80, blank=True, default="")
    fecha_compra = models.DateField(null=True, blank=True)
    # ADR 0069: lo escribe el Técnico. Sin él no se estima el costo del paro.
    costo_hora_paro = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                          validators=[MinValueValidator(0)])

    objects = PymeManager()

    class Meta:
        db_table = "activos_maquina"
        constraints = [
            models.CheckConstraint(condition=models.Q(umbral__gte=0, umbral__lte=1), name="maquina_umbral_0_1"),
            models.CheckConstraint(condition=models.Q(costo_hora_paro__gte=0) | models.Q(costo_hora_paro__isnull=True),
                                   name="maquina_costo_no_negativo"),
            models.UniqueConstraint(fields=["pyme", "nombre"], name="maquina_nombre_unico_por_pyme"),
            models.UniqueConstraint(
                fields=["pyme", "numero_serie"],
                condition=models.Q(numero_serie__isnull=False),
                name="maquina_serie_unica_por_pyme",
            ),
        ]

    def clean(self) -> None:
        if self.fecha_compra and self.fecha_compra > timezone.localdate():
            raise ValidationError({"fecha_compra": "La fecha de compra no puede ser futura."})

    def __str__(self) -> str:
        return self.nombre
