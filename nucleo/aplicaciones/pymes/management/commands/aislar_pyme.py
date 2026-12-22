"""DT-42 (SI-06): corta o restablece el acceso de una PYME. Guía: docs/seguridad/respuesta-a-incidentes.md.

Al aislar se revocan además sus refresh: quien tuviera una sesión robada no la recupera al levantar el corte.
"""
import logging
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from aplicaciones.pymes.models import Pyme
from nucleo_comun.registro import evento


class Command(BaseCommand):
    help = "Aísla una PYME durante un incidente (o la restablece con --levantar)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("pyme_id", type=int)
        parser.add_argument("--levantar", action="store_true")

    def handle(self, *args: Any, **opciones: Any) -> None:
        with transaction.atomic():
            pyme = Pyme.objects.select_for_update().filter(pk=opciones["pyme_id"]).first()
            if pyme is None:
                raise CommandError(f"No existe la PYME {opciones['pyme_id']}.")
            levantar = opciones["levantar"]
            pyme.aislada_desde = None if levantar else (pyme.aislada_desde or timezone.now())
            pyme.save(update_fields=["aislada_desde"])
            revocados = 0
            if not levantar:
                vivos = OutstandingToken.objects.filter(user__pyme=pyme, blacklistedtoken__isnull=True)
                revocados = len(BlacklistedToken.objects.bulk_create([BlacklistedToken(token=t) for t in vivos]))
        evento("pyme_restablecida" if levantar else "pyme_aislada", logging.WARNING, pyme=pyme.pk)
        self.stdout.write(f"PYME {pyme.pk} restablecida." if levantar
                          else f"PYME {pyme.pk} aislada; {revocados} sesiones revocadas.")
