"""Borra los `jti` caducados de la caché de replay (DT-97). Lo ejecuta `infra/scripts/limpiar-tokens.sh` con el rol de migraciones."""
from django.core.management.base import BaseCommand

from aplicaciones.internos.replay import depurar


class Command(BaseCommand):
    help = "Borra los jti de tokens de servicio ya vencidos."

    def handle(self, *args, **opciones):
        self.stdout.write(f"jti caducados borrados: {depurar()}")
