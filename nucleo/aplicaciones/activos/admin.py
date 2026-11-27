"""Configuración de máquinas y umbrales para el Administrador (R-01) (Plan, HU-02; ADR 0010). Siempre filtrada por PYME."""
from django.contrib import admin

from nucleo_comun.roles import Rol

from .models import Maquina


ROLES_QUE_CONFIGURAN = {Rol.ADMIN}   # Matriz §6.1: «Registrar máquinas y umbrales por API (RF-03, ADR 0038)»


@admin.register(Maquina)
class MaquinaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "umbral")
    exclude = ("pyme",)

    def _autorizado(self, request):
        return request.user.is_active and request.user.rol in ROLES_QUE_CONFIGURAN

    # Django llama a has_view_permission y has_change_permission con y sin objeto, y a has_add_permission y has_module_permission sin él:
    # cada método lleva la firma que Django usa.
    def has_module_permission(self, request):
        return self._autorizado(request)

    def has_view_permission(self, request, obj=None):
        return self._autorizado(request)

    def has_add_permission(self, request):
        return self._autorizado(request)

    def has_change_permission(self, request, obj=None):
        return self._autorizado(request)

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return Maquina.objects.de(request.user.pyme)

    def save_model(self, request, obj, form, change):
        obj.pyme = request.user.pyme  # la PYME la fija el servidor, no el formulario
        super().save_model(request, obj, form, change)
