"""Crea el primer Administrador de un despliegue sin demo (DT-144, RF-37).

Lee `ADMIN_INICIAL_CORREO` y `ADMIN_INICIAL_CLAVE` (secretos del despliegue). Solo actúa si no hay ningún
Administrador, y la cuenta nace obligada a cambiar la clave. La clave nunca se imprime.
"""
from typing import Any

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email

from nucleo_comun.entorno import leer
from nucleo_comun.roles import Rol


class Command(BaseCommand):
    help = "Crea el primer Administrador de la aplicación si no existe ninguno"

    def handle(self, *args: Any, **opciones: Any) -> None:
        correo, clave = leer("ADMIN_INICIAL_CORREO", ""), leer("ADMIN_INICIAL_CLAVE", "")
        if not (correo or clave):
            return
        usuarios: Any = get_user_model().objects
        if usuarios.filter(rol=Rol.ADMINISTRADOR).exists():
            return
        datos = {"nombre": "Administrador", "rol": Rol.ADMINISTRADOR, "pyme": None, "debe_cambiar_clave": True}
        try:
            validate_email(correo)
            validate_password(clave, get_user_model()(email=correo, **datos))
        except ValidationError as error:  # los mensajes de Django describen la regla, nunca el valor
            raise CommandError("ADMIN_INICIAL_CORREO o ADMIN_INICIAL_CLAVE no sirven: "
                               + " ".join(error.messages)) from None
        usuarios.create_user(correo, clave, **datos)
        self.stdout.write("Primer Administrador creado; deberá cambiar su contraseña al entrar.")
