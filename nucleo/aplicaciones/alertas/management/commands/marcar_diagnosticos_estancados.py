"""ADR 0048: cierra Diagnósticos En proceso que el Asistente no terminó en 90 s.

Comando interno, no expuesto al proxy. Usa la única salida permitida del filtro por
PYME (`sin_filtro_de_pyme`) porque un watchdog no pertenece a una PYME: recorre todas.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from aplicaciones.alertas.models import Diagnostico, EstadoDiagnostico

TIEMPO_LIMITE = timedelta(seconds=90)


class Command(BaseCommand):
    help = "Marca como Incompleto los Diagnósticos En proceso con más de 90 s."

    def handle(self, *args, **opciones):
        corte = timezone.now() - TIEMPO_LIMITE
        cerrados = (Diagnostico.objects.sin_filtro_de_pyme()
                    .filter(estado=EstadoDiagnostico.EN_PROCESO, creado_en__lt=corte)
                    .update(estado=EstadoDiagnostico.INCOMPLETO, etapa=""))
        self.stdout.write(f"diagnósticos cerrados por watchdog: {cerrados}")
