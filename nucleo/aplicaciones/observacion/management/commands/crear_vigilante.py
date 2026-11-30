"""Asegura el usuario R-05 de demostración con la clave de demo del despliegue.

La contraseña se lee de DEMO_CLAVE (secreto del dashboard) y nunca se imprime.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from nucleo_comun.entorno import leer
from nucleo_comun.roles import Rol

CORREO = "vigilante@demo.fabpilot.mx"


class Command(BaseCommand):
    help = "Crea o actualiza el Vigilante de la aplicacion para la demo"

    def handle(self, *args, **opciones):
        clave = leer("DEMO_CLAVE", "")
        if not clave:
            self.stdout.write("AVISO: sin DEMO_CLAVE no se siembra el Vigilante")
            return
        usuario, _ = get_user_model().objects.update_or_create(
            email=CORREO,
            defaults={"nombre": "Vigilante Demo", "rol": Rol.OPERADOR_PLATAFORMA, "pyme": None, "is_active": True},
        )
        usuario.set_password(clave)
        usuario.save(update_fields=["password"])
        self.stdout.write(f"Vigilante listo: {CORREO}")
