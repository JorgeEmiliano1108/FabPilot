"""Formulario de acceso al admin de Django con bloqueo por intentos (DT-57, RF-01).

Reutiliza el MISMO módulo `cuentas.bloqueo` que la API: una sola fuente de la regla (5 intentos / 15 min,
por cuenta e IP, sin oráculo). Aquí solo se traduce el resultado a un error de formulario legible.
"""
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from . import bloqueo


class FormularioDeAccesoAdmin(AuthenticationForm):
    def __init__(self, request=None, *args, **kwargs):
        super().__init__(request, *args, **kwargs)
        self._ip = request.META.get("REMOTE_ADDR", "") if request is not None else ""

    def clean(self):
        correo = self.data.get("username", "")
        if bloqueo.segundos_de_bloqueo(correo, self._ip):
            raise ValidationError(_("Demasiados intentos fallidos. Inténtalo de nuevo más tarde."), code="bloqueado")
        try:
            resultado = super().clean()
        except ValidationError:
            bloqueo.registrar_fallo(correo, self._ip)
            raise
        bloqueo.registrar_exito(correo, self._ip)
        return resultado
