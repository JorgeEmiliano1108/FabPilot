from django.apps import AppConfig


class CuentasConfig(AppConfig):
    name = "aplicaciones.cuentas"

    def ready(self):
        # DT-57: el admin de Django usa el mismo bloqueo por intentos que la API.
        from django.contrib import admin
        from .forms_admin import FormularioDeAccesoAdmin
        admin.site.login_form = FormularioDeAccesoAdmin
