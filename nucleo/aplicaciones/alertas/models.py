"""Alerta, Diagnóstico y Evidencia (RF-06, RF-07).

Un módulo profundo: una Alerta tiene como máximo un Diagnóstico y ese Diagnóstico cita
cero o más Evidencias. Con cero evidencias el estado es `sin_evidencia_suficiente`,
que es un resultado válido, no un error (CONTEXTO.md). Todas las consultas pasan por
`PymeManager`: no existe una forma silenciosa de leer la Alerta de otra PYME.
"""
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from nucleo_comun.pyme import PymeManager


class EstadoDiagnostico(models.TextChoices):
    EN_PROCESO = "en_proceso", "En proceso"
    COMPLETO = "completo", "Completo"
    INCOMPLETO = "incompleto", "Incompleto"
    SIN_EVIDENCIA = "sin_evidencia_suficiente", "Sin evidencia suficiente"


class TipoEvidencia(models.TextChoices):
    LECTURA = "lectura", "Lectura"
    PARO = "paro", "Paro"
    FICHA = "ficha", "Ficha"
    COMPONENTE = "componente", "Componente"
    MANUAL = "manual", "Manual"


class Alerta(models.Model):
    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="alertas")
    maquina = models.ForeignKey("activos.Maquina", on_delete=models.PROTECT, related_name="alertas")
    puntaje = models.DecimalField(max_digits=3, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(1)])
    umbral = models.DecimalField(max_digits=3, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(1)])
    creada_en = models.DateTimeField(auto_now_add=True)

    objects = PymeManager()

    class Meta:
        db_table = "alertas_alerta"
        constraints = [
            models.CheckConstraint(condition=models.Q(puntaje__gte=0, puntaje__lte=1), name="alerta_puntaje_0_1"),
            models.CheckConstraint(condition=models.Q(umbral__gte=0, umbral__lte=1), name="alerta_umbral_0_1"),
        ]

    def __str__(self) -> str:
        return f"Alerta {self.pk}: {self.maquina} ({self.puntaje})"


class Diagnostico(models.Model):
    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="diagnosticos")
    alerta = models.OneToOneField(Alerta, on_delete=models.PROTECT, related_name="diagnostico")
    estado = models.CharField(max_length=24, choices=EstadoDiagnostico.choices, default=EstadoDiagnostico.COMPLETO)
    # F1: etapa real informada por C-04; vacía cuando ya hay resultado final (ADR 0048).
    etapa = models.CharField(max_length=24, blank=True, default="")
    causa_probable = models.CharField(max_length=300, blank=True)
    traza_id = models.CharField(max_length=64, blank=True)  # RF-11: ID de la traza del Asistente de IA
    duracion_ms = models.PositiveIntegerField(default=0)  # S11: latencia observada del Asistente
    creado_en = models.DateTimeField(auto_now_add=True)
    # Ola 5 / ADR 0048 enmendada: el Diagnóstico es también la fila durable del outbox.
    intentos = models.PositiveIntegerField(default=0)
    disponible_en = models.DateTimeField(default=timezone.now)
    bloqueado_hasta = models.DateTimeField(null=True, blank=True)
    # Ficha del lease vigente: solo el worker que lo recibió al reclamar puede liberar la fila.
    lease = models.CharField(max_length=32, blank=True, default="")

    objects = PymeManager()

    class Meta:
        db_table = "alertas_diagnostico"

    def __str__(self) -> str:
        return f"Diagnóstico de {self.alerta_id}: {self.estado}"


class Evidencia(models.Model):
    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="evidencias")
    diagnostico = models.ForeignKey(Diagnostico, on_delete=models.PROTECT, related_name="evidencia_set")
    tipo = models.CharField(max_length=16, choices=TipoEvidencia.choices)
    referencia = models.CharField(max_length=64)  # «L-20481», «P-318», «F-12», «C-7»
    resumen = models.CharField(max_length=300, blank=True)  # foto ya enmascarada de lo que vio el agente
    fecha = models.CharField(max_length=32, blank=True)  # ISO de la lectura/paro/ficha, sin inventar horas
    # F2: cuando la cita viene de un Manual aprobado, se guarda de dónde y qué página (ADR 0044).
    fuente = models.CharField(max_length=120, blank=True)
    pagina = models.PositiveIntegerField(null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    objects = PymeManager()

    class Meta:
        db_table = "alertas_evidencia"
        constraints = [
            models.UniqueConstraint(fields=["diagnostico", "tipo", "referencia"], name="evidencia_unica_por_diagnostico"),
        ]

    def __str__(self) -> str:
        return f"{self.tipo}:{self.referencia}"
