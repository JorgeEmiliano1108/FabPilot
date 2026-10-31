"""Configuración de máquinas y umbrales para R-01/R-02 (Plan, HU-02; ADR 0010). Siempre filtrada por PYME."""
from django.contrib import admin

from nucleo_comun.roles import Rol

from .models import Maquina


@admin.register(Maquina)
class MaquinaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "umbral")
    exclude = ("pyme",)

    def _autorizado(self, request):
        return request.user.is_active and request.user.rol in {Rol.ADMIN, Rol.JEFE_MANTENIMIENTO}

    has_module_permission = has_view_permission = has_add_permission = _autorizado

    def has_change_permission(self, request, obj=None):
        return self._autorizado(request)

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return Maquina.objects.de(request.user.pyme)

    def save_model(self, request, obj, form, change):
        obj.pyme = request.user.pyme  # la PYME la fija el servidor, no el formulario
        super().save_model(request, obj, form, change)
