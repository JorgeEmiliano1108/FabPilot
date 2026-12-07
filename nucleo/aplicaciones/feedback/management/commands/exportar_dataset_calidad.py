"""Exporta un dataset anonimizado para evaluación en dev/CI (ADR 0047)."""
import hashlib
import json

from django.apps import apps
from django.core.management.base import BaseCommand

from aplicaciones.feedback import servicio


class Command(BaseCommand):
    help = "Escribe en stdout un JSONL sin nombres, correos ni identificadores de PYME."

    def handle(self, *args, **opciones):
        diagnostico = apps.get_model("alertas", "Diagnostico")
        evidencia = apps.get_model("alertas", "Evidencia")
        for diag in diagnostico.objects.sin_filtro_de_pyme().order_by("pk"):
            citas = list(evidencia.objects.sin_filtro_de_pyme().filter(diagnostico=diag).values_list("referencia", flat=True))
            self.stdout.write(json.dumps({
                "diagnostico": hashlib.sha256(str(diag.pk).encode()).hexdigest()[:12],
                "estado": diag.estado,
                "causa_probable": servicio.enmascarar(diag.causa_probable, diag.pyme),
                "evidencia": [servicio.enmascarar(c, diag.pyme) for c in citas],
            }, ensure_ascii=False))
