"""Asegura el usuario R-05 de demostración; la clave de demo del despliegue solo se aplica al crearlo.

La contraseña se lee de DEMO_CLAVE (secreto del dashboard) y nunca se imprime.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from aplicaciones.cuentas.clave_demo import aplicar_clave_demo
from nucleo_comun.entorno import leer
from nucleo_comun.roles import Rol

CORREO = "admin@demo.fabpilot.mx"


class Command(BaseCommand):
    help = "Crea el Administrador de la aplicación para la demo"

    def handle(self, *args, **opciones):
        clave = leer("DEMO_CLAVE", "")
        if not clave:
            self.stdout.write("AVISO: sin DEMO_CLAVE no se siembra el Administrador")
            return
        usuario, _ = get_user_model().objects.update_or_create(
            email=CORREO,
            defaults={"nombre": "Administrador Demo", "rol": Rol.ADMINISTRADOR, "pyme": None},
        )
        aplicar_clave_demo(usuario, clave)
        self.stdout.write(f"Administrador listo: {CORREO}")
