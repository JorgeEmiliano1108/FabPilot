"""El Usuario autenticado de una petición, con su tipo (`request.user` es `Usuario | AnonymousUser`)."""
from rest_framework.exceptions import NotAuthenticated, PermissionDenied
from rest_framework.request import Request

from aplicaciones.pymes.models import Pyme

from .models import Usuario


def usuario_de(request: Request) -> Usuario:
    """Las vistas de usuario ya pasaron por `RolPermitido`; esta comprobación evita que un descuido ahí se vuelva un 500."""
    usuario = request.user
    if not isinstance(usuario, Usuario):
        raise NotAuthenticated()
    return usuario


def pyme_del_usuario(request: Request) -> Pyme:
    """La PYME del usuario autenticado (nunca del cuerpo). R-05 no tiene PYME: los permisos ya lo excluyen, aquí se vuelve un 403 y no un fallo."""
    pyme = usuario_de(request).pyme
    if pyme is None:
        raise PermissionDenied()
    return pyme


def pyme_id_del_usuario(request: Request) -> int:
    """Igual que `pyme_del_usuario`, pero devuelve solo el id: sin la consulta que carga la PYME."""
    pyme_id = usuario_de(request).pyme_id
    if pyme_id is None:
        raise PermissionDenied()
    return pyme_id
