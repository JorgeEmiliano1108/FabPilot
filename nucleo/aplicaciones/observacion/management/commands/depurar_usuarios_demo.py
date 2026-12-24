"""Deja solo las cuentas demo permitidas. Falla cerrado si aparece una cuenta no demo."""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import ProtectedError

PERMITIDOS = {"tecnico@demo.fabpilot.mx", "admin@demo.fabpilot.mx"}


class Command(BaseCommand):
    help = "Elimina cuentas demo sobrantes; no toca cuentas reales"

    @transaction.atomic
    def handle(self, *args, **opciones):
        usuarios = get_user_model().objects.all()
        externos = [u.email for u in usuarios if not u.email.endswith("@demo.fabpilot.mx")]
        if externos:
            raise CommandError(f"hay cuentas no demo; no se borra nada: {', '.join(sorted(externos))}")
        sobrantes = [u for u in usuarios if u.email not in PERMITIDOS]
        for usuario in sobrantes:
            try:
                usuario.delete()
            except ProtectedError:  # la bitácora la cita y no se borra: se queda sin acceso
                usuario.is_active = False
                usuario.save(update_fields=["is_active"])
        self.stdout.write(f"cuentas retiradas: {len(sobrantes)}")
