from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from nucleo_comun.pyme import PymeManager


class Maquina(models.Model):
    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="maquinas")
    nombre = models.CharField(max_length=150)
    # RF-03: umbral entre 0 y 1; solo lectura en la app.
    umbral = models.DecimalField(max_digits=3, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(1)])
    # RF-06: último puntaje de riesgo calculado; la demo lo siembra y P2 lo ordena de mayor a menor.
    puntaje_riesgo = models.DecimalField(max_digits=3, decimal_places=2, default=0,
                                         validators=[MinValueValidator(0), MaxValueValidator(1)])
    # S9 (RF-07): ficha técnica de la Máquina. Vacía por defecto: sin dato no se inventa longevidad.
    tipo = models.CharField(max_length=80, blank=True)
    fabricante = models.CharField(max_length=120, blank=True)
    modelo = models.CharField(max_length=120, blank=True)
    # Dato sensible de inventario: nunca se envía al modelo ni se publica en la API de la app.
    numero_serie = models.CharField(max_length=120, blank=True)
    fecha_puesta_en_marcha = models.DateField(null=True, blank=True)
    horas_de_operacion = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                             validators=[MinValueValidator(0)])

    objects = PymeManager()

    class Meta:
        db_table = "activos_maquina"
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(umbral__gte=0, umbral__lte=1), name="maquina_umbral_0_1"),
            models.CheckConstraint(condition=models.Q(puntaje_riesgo__gte=0, puntaje_riesgo__lte=1), name="maquina_puntaje_0_1"),
            models.UniqueConstraint(fields=["pyme", "nombre"], name="maquina_nombre_unico_por_pyme"),
        ]

    def __str__(self):
        return self.nombre


class Componente(models.Model):
    """S9 (RF-07): pieza instalada en una Máquina, con su vida útil y su mantenimiento.

    `horas_al_instalar` se mide en el mismo contador que `Maquina.horas_de_operacion`. Si falta, la longevidad
    del componente queda en `None`: el sistema no reparte horas a ciegas.
    """

    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="componentes")
    maquina = models.ForeignKey(Maquina, on_delete=models.PROTECT, related_name="componentes")
    nombre = models.CharField(max_length=150)
    marca = models.CharField(max_length=80, blank=True)
    modelo = models.CharField(max_length=80, blank=True)
    fecha_instalacion = models.DateField(null=True, blank=True)
    horas_al_instalar = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                            validators=[MinValueValidator(0)])
    vida_util_horas = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                          validators=[MinValueValidator(0.01)])
    intervalo_mantenimiento_horas = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                                        validators=[MinValueValidator(0.01)])

    objects = PymeManager()

    class Meta:
        db_table = "activos_componente"
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(horas_al_instalar__gte=0), name="componente_horas_instalar_0"),
            models.CheckConstraint(condition=models.Q(vida_util_horas__gt=0), name="componente_vida_util_positiva"),
            models.CheckConstraint(condition=models.Q(intervalo_mantenimiento_horas__gt=0),
                                   name="componente_intervalo_positivo"),
            models.UniqueConstraint(fields=["maquina", "nombre"], name="componente_nombre_unico_por_maquina"),
        ]

    def __str__(self):
        return f"{self.nombre} ({self.maquina_id})"
