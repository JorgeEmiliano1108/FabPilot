"""Alertas, diagnósticos, evidencia y catálogo de repuestos de la demo (RF-06 a RF-08).

Los cuatro modelos llevan los metadatos mínimos de ADR 0016 (PYME, creador y fecha) y el gestor obligatorio por PYME.
El catálogo de repuestos es de la PYME: dos empresas pueden tener el mismo código con precios distintos.
"""
from django.db import models

from nucleo_comun.metadatos import MetadatosDeOperacion, restriccion_de_tipo_de_creador

from nucleo_comun.pyme import PymeManager


class Repuesto(MetadatosDeOperacion):
    codigo = models.CharField(max_length=40)
    nombre = models.CharField(max_length=150)
    precio = models.DecimalField(max_digits=12, decimal_places=2)

    objects = PymeManager()

    class Meta:
        db_table = "alertas_repuesto"
        constraints = [
            restriccion_de_tipo_de_creador("repuesto_creado_por_tipo_valido"),
            models.CheckConstraint(condition=models.Q(precio__gte=0), name="repuesto_precio_no_negativo"),
            models.UniqueConstraint(fields=["pyme", "codigo"], name="repuesto_codigo_unico_por_pyme"),
        ]

    def __str__(self):
        return f"{self.codigo} {self.nombre}"


class Alerta(MetadatosDeOperacion):
    class Estado(models.TextChoices):
        EN_PROCESO = "en_proceso", "En proceso"
        COMPLETA = "completa", "Completa"
        SIN_EVIDENCIA = "sin_evidencia", "Sin evidencia suficiente"
        INCOMPLETA = "incompleta", "Incompleta"

    codigo = models.CharField(max_length=20)
    maquina = models.ForeignKey("activos.Maquina", on_delete=models.PROTECT, related_name="alertas")
    puntaje = models.DecimalField(max_digits=3, decimal_places=2)
    umbral = models.DecimalField(max_digits=3, decimal_places=2)
    fecha = models.DateTimeField()
    estado = models.CharField(max_length=13, choices=Estado.choices, default=Estado.EN_PROCESO)
    repuesto_sugerido = models.ForeignKey(Repuesto, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    cantidad_sugerida = models.PositiveIntegerField(default=1)
    # ADR 0016 §6 / TL-5: procedencia de la predicción. Vacío en alertas sembradas; C-05 lo envía al crear (F-2).
    modelo_version = models.CharField(max_length=64, blank=True, default="")
    huella_datos = models.CharField(max_length=64, blank=True, default="")
    lecturas_ids = models.JSONField(default=list, blank=True)

    objects = PymeManager()

    class Meta:
        db_table = "alertas_alerta"
        ordering = ["-fecha", "-id"]
        constraints = [
            restriccion_de_tipo_de_creador("alerta_creado_por_tipo_valido"),
            models.CheckConstraint(condition=models.Q(estado__in=["en_proceso", "completa", "sin_evidencia", "incompleta"]), name="alerta_estado_valido"),
            models.CheckConstraint(condition=models.Q(puntaje__gte=0, puntaje__lte=1), name="alerta_puntaje_0_1"),
            models.CheckConstraint(condition=models.Q(umbral__gte=0, umbral__lte=1), name="alerta_umbral_0_1"),
            models.CheckConstraint(condition=models.Q(cantidad_sugerida__gt=0), name="alerta_cantidad_positiva"),
            models.UniqueConstraint(fields=["pyme", "codigo"], name="alerta_codigo_unico_por_pyme"),
        ]

    def __str__(self):
        return f"Alerta {self.pk}: {self.maquina} ({self.estado})"


class Diagnostico(MetadatosDeOperacion):
    class Estado(models.TextChoices):
        COMPLETA = "completa", "Completa"
        SIN_EVIDENCIA = "sin_evidencia", "Sin evidencia suficiente"
        INCOMPLETA = "incompleta", "Incompleta"

    alerta = models.OneToOneField(Alerta, on_delete=models.CASCADE, related_name="diagnostico")
    causa_probable = models.CharField(max_length=300, blank=True)
    estado = models.CharField(max_length=13, choices=Estado.choices, default=Estado.COMPLETA)

    objects = PymeManager()

    class Meta:
        db_table = "alertas_diagnostico"
        constraints = [
            restriccion_de_tipo_de_creador("diagnostico_creado_por_tipo_valido"),
            models.CheckConstraint(condition=models.Q(estado__in=["completa", "sin_evidencia", "incompleta"]), name="diagnostico_estado_valido"),
        ]


class Evidencia(MetadatosDeOperacion):
    class Tipo(models.TextChoices):
        LECTURA = "lectura", "Lectura"
        PARO = "paro", "Paro"

    alerta = models.ForeignKey(Alerta, on_delete=models.CASCADE, related_name="evidencias")
    tipo = models.CharField(max_length=7, choices=Tipo.choices)
    referencia = models.CharField(max_length=40)
    detalle = models.CharField(max_length=300, blank=True)

    objects = PymeManager()

    class Meta:
        db_table = "alertas_evidencia"
        ordering = ["id"]
        constraints = [
            restriccion_de_tipo_de_creador("evidencia_creado_por_tipo_valido"),
            models.CheckConstraint(condition=models.Q(tipo__in=["lectura", "paro"]), name="evidencia_tipo_valido"),
        ]
