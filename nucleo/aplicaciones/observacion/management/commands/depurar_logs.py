from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from aplicaciones.observacion.models import RegistroDeSistema


class Command(BaseCommand):
    help = "Aplica la retención de logs del sistema (7 días y 2 000 filas por defecto)."

    def add_arguments(self, parser):
        parser.add_argument("--dias", type=int, default=7)
        parser.add_argument("--maximo", type=int, default=2000)

    def handle(self, *args, **opciones):
        corte = timezone.now() - timedelta(days=opciones["dias"])
        viejos, _ = RegistroDeSistema.objects.filter(creado__lt=corte).delete()
        sobrantes = list(RegistroDeSistema.objects.order_by("-creado")
                         .values_list("pk", flat=True)[opciones["maximo"]:])
        recientes = RegistroDeSistema.objects.filter(pk__in=sobrantes).delete()[0] if sobrantes else 0
        self.stdout.write(f"Logs borrados: {viejos + recientes}")
