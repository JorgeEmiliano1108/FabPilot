"""Crea sugerencias de mantenimiento vencidas como Notificaciones, una vez por fecha y máquina.

Se ejecuta como `python manage.py generar_notificaciones_mantenimiento` (programable desde
el orquestador). Nunca escribe en otra PYME que no sea la dueña de la máquina.
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from aplicaciones.activos.models import Maquina
from aplicaciones.notificaciones.models import Notificacion
from aplicaciones.pymes.models import Pyme

from aplicaciones.mantenimiento.servicio import ServicioDeMantenimiento


class Command(BaseCommand):
    help = "Genera notificaciones de mantenimiento vencidas, sin duplicar las no leídas."

    def handle(self, *args, **options):
        servicio = ServicioDeMantenimiento()
        ahora = timezone.now()
        creadas = 0
        for pyme in Pyme.objects.all():
            for maquina in Maquina.objects.de(pyme):
                for sugerencia in servicio.notificacionesPara(maquina, ahora=ahora):
                    referencia = f"maquina:{maquina.pk}:{sugerencia.fecha_sugerida.isoformat()}"
                    with transaction.atomic():
                        ya_existe = (Notificacion.objects.de(pyme)
                                     .filter(tipo=Notificacion.Tipo.MANTENIMIENTO, leida=False,
                                             referencia_id=referencia).exists())
                        if ya_existe:
                            continue
                        Notificacion.objects.create(
                            pyme=pyme, tipo=Notificacion.Tipo.MANTENIMIENTO,
                            titulo=sugerencia.titulo, cuerpo=sugerencia.cuerpo,
                            referencia_id=referencia,
                        )
                    creadas += 1
        self.stdout.write(f"{creadas} notificaciones de mantenimiento creadas.")
