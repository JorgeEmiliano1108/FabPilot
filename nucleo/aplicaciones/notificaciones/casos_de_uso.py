"""Crear notificaciones para los administradores de una PYME (RF-12, DESIGN.md P7, F-8).

El destinatario debe pertenecer a la PYME: Django no permite una `CheckConstraint` sobre un campo de otra tabla
(`usuario__pyme_id`), así que se valida aquí. El título es un código sin datos personales: la app compone el detalle.
"""
from aplicaciones.cuentas.models import Usuario
from nucleo_comun.roles import Rol

from .models import Notificacion


class DestinatarioAjeno(ValueError):
    """El usuario no pertenece a la PYME de la notificación (RF-02/P-S02)."""


def crear_notificacion(*, pyme, usuario, tipo, titulo, alerta=None, borrador=None) -> Notificacion:
    if usuario.pyme_id != pyme.pk:
        raise DestinatarioAjeno()
    if not titulo or "@" in titulo or "\n" in titulo:
        raise ValueError("El título debe ser un código sin datos personales.")
    return Notificacion.objects.create(
        pyme=pyme, usuario=usuario, tipo=tipo, titulo=titulo, alerta=alerta, borrador=borrador,
        creado_por_tipo="cuenta_de_servicio", creado_por="SA-02",
    )


def notificar_a_administradores(*, pyme, tipo, titulo, alerta=None, borrador=None) -> list[Notificacion]:
    """Crea una notificación por cada administrador activo de la PYME (RF-12: quien puede actuar es R-01)."""
    return [
        crear_notificacion(pyme=pyme, usuario=u, tipo=tipo, titulo=titulo, alerta=alerta, borrador=borrador)
        for u in Usuario.objects.filter(pyme=pyme, rol=Rol.ADMIN, is_active=True)
    ]
