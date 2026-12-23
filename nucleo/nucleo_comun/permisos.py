"""Permisos por rol. Denegar por defecto (Matriz §6, RNF-03)."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from rest_framework.permissions import BasePermission

if TYPE_CHECKING:  # DRF carga este módulo mientras importa `views`: importar APIView aquí en ejecución sería un ciclo
    from rest_framework.request import Request
    from rest_framework.views import APIView

from .roles import Rol


class DenegarPorDefecto(BasePermission):
    """Permiso por defecto de DRF: ninguna vista queda abierta por olvido."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        return False


class RolPermitido(BasePermission):
    """La vista declara `roles_por_accion = {"list": {Rol.TECNICO, ...}}`. Lo no declarado se deniega."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        usuario: Any = request.user
        if not (usuario and usuario.is_authenticated and usuario.is_active):
            return False
        permitidos = getattr(view, "roles_por_accion", {}).get(getattr(view, "action", None), ())
        return usuario.rol in permitidos


class SoloVigilante(BasePermission):
    """Solo R-05 ve el panel de plataforma. Los roles de PYME quedan fuera aunque estén autenticados."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        usuario: Any = request.user
        return bool(usuario and usuario.is_authenticated and usuario.is_active
                    and usuario.rol == Rol.OPERADOR_PLATAFORMA)
