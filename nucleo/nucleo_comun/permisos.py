"""Permisos por rol. Denegar por defecto (Matriz §6, RNF-03)."""
from rest_framework.permissions import BasePermission

from .roles import Rol


class DenegarPorDefecto(BasePermission):
    """Permiso por defecto de DRF: ninguna vista queda abierta por olvido."""

    def has_permission(self, request, view):
        return False


class RolPermitido(BasePermission):
    """La vista declara `roles_por_accion = {"list": {Rol.ADMIN, ...}}`. Lo no declarado se deniega."""

    def has_permission(self, request, view):
        usuario = request.user
        if not (usuario and usuario.is_authenticated and usuario.is_active):
            return False
        permitidos = getattr(view, "roles_por_accion", {}).get(getattr(view, "action", None), ())
        return usuario.rol in permitidos


class SoloVigilante(BasePermission):
    """Solo R-05 ve el panel de plataforma. Los roles de PYME quedan fuera aunque estén autenticados."""

    def has_permission(self, request, view):
        usuario = request.user
        return bool(usuario and usuario.is_authenticated and usuario.is_active
                    and usuario.rol == Rol.OPERADOR_PLATAFORMA)
