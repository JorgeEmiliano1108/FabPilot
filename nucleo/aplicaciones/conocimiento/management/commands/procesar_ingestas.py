"""Procesa la cola de ingestas de Manuales (ADR 0050), como los demás temporizadores del núcleo."""
from django.core.management.base import BaseCommand

from aplicaciones.conocimiento.models import IngestaDeManual
from aplicaciones.conocimiento.servicio import procesar_ingesta
from aplicaciones.pymes.models import Pyme


class Command(BaseCommand):
    help = "Extrae un lote de Ingestas en cola y deja los Manuales pendientes de revisión."

    def add_arguments(self, parser):
        parser.add_argument("--limite", type=int, default=5)

    def handle(self, *args, **opciones):
        procesadas = 0
        for pyme in Pyme.objects.all():
            pendientes = (IngestaDeManual.objects.de(pyme)
                          .filter(estado=IngestaDeManual.Estado.EN_COLA)
                          .order_by("creado_en")[:max(1, opciones["limite"])])
            for ingesta in pendientes:
                procesar_ingesta(ingesta)
                procesadas += 1
                self.stdout.write(f"ingesta {ingesta.pk} -> {ingesta.estado}")
        self.stdout.write(f"{procesadas} ingestas procesadas.")
