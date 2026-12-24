"""Comprueba la frescura del pipeline de predicción (ND-04, rebanada 09).

Sale con código distinto de 0 si alguna Máquina activa tiene el Puntaje atrasado o no tiene
Puntaje, para que el timer deje el aviso en el panel del Administrador y el fallo sea visible.
"""
import json

from django.core.management.base import BaseCommand, CommandError

from aplicaciones.observacion import frescura


class Command(BaseCommand):
    help = "Verifica que el pipeline de predicción haya evaluado en los últimos 30 minutos."

    def add_arguments(self, parser):
        parser.add_argument("--plazo", type=int, default=frescura.PLAZO_MINUTOS,
                            help="Minutos máximos de antigüedad del último Puntaje.")

    def handle(self, *args, **opciones):
        resultado = frescura.verificar(plazo_minutos=opciones["plazo"])
        self.stdout.write(json.dumps(resultado))
        if not resultado["ok"]:
            raise CommandError("El pipeline de predicción no está fresco.")
