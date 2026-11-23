"""Casos de uso de las órdenes: decidir un borrador (RF-09, RF-11; DT-37, DT-38) y crearlo desde un agente (T-05, RF-08, F-5).

Los casos de uso no saben de HTTP. Todo ocurre en una sola transacción con la fila bloqueada cuando hace falta:
el estado, la decisión y la bitácora se escriben juntos o no se escribe nada. `select_for_update` hace que una segunda
decisión simultánea espere a la primera y la encuentre decidida; la restricción única de `Aprobacion` es el respaldo.
"""

from django.db import IntegrityError, transaction

from aplicaciones.alertas.models import Alerta, Repuesto
from aplicaciones.bitacora.registrar import registrar_evento

from .estados import Estado, decidir
from .models import Aprobacion, Borrador
from nucleo_comun.errores import Conflicto


class BorradorNoEncontrado(Exception):
    """No existe en la PYME de quien decide (un borrador de otra PYME tampoco existe para él, RF-02)."""


class ReferenciaNoEncontrada(Exception):
    """La alerta o el repuesto no existen en la PYME del token (RF-02)."""


class FueraDeLimite(Exception):
    """El monto (precio × cantidad) supera el límite de la PYME (P-S06)."""


def decidir_borrador(*, pyme, borrador_id, decision, usuario) -> Borrador:
    """Aprueba o rechaza el borrador `borrador_id` de `pyme` en nombre de `usuario`. `TransicionInvalida` si ya estaba decidido."""
    with transaction.atomic():
        try:
            borrador = Borrador.objects.de(pyme).select_for_update().get(pk=borrador_id)
        except Borrador.DoesNotExist:
            raise BorradorNoEncontrado(borrador_id) from None
        nuevo = decidir(Estado(borrador.estado), decision)
        borrador.estado = nuevo.value
        borrador.save(update_fields=["estado"])
        Aprobacion.objects.create(borrador=borrador, pyme=borrador.pyme, resultado=nuevo.value, creado_por_tipo="persona", creado_por=str(usuario.pk))
        registrar_evento(pyme=borrador.pyme, usuario=usuario, accion=f"{decision.value} borrador",
                         referencia=f"borrador:{borrador.pk}")
    return borrador


def crear_borrador_desde_agente(*, pyme_id, alerta_id, repuesto_id, cantidad, traza_id="") -> Borrador:
    """T-05: crea un borrador pendiente. SA-02 nunca aprueba ni envía (P-S06)."""
    alerta = Alerta.objects.de(pyme_id).filter(pk=alerta_id).first()
    repuesto = Repuesto.objects.de(pyme_id).filter(pk=repuesto_id).first()
    if alerta is None or repuesto is None:
        raise ReferenciaNoEncontrada()
    monto = repuesto.precio * cantidad
    if monto > alerta.pyme.limite_monto:
        # RF-08 / PRD S6: no se crea el Borrador, pero el Administrador (R-01) recibe el aviso
        # y la Bitácora registra por qué se omitió, en la misma transacción y con la traza (RF-11).
        from aplicaciones.notificaciones.casos_de_uso import notificar_a_administradores

        with transaction.atomic():
            registrar_evento(
                pyme=alerta.pyme, cuenta_servicio="SA-02", accion="omitir borrador por limite de monto",
                referencia=f"alerta:{alerta.pk}", traza_id=traza_id,
            )
            notificar_a_administradores(
                pyme=alerta.pyme, tipo="alerta", titulo="Borrador omitido por limite de monto", alerta=alerta,
            )
        raise FueraDeLimite()
    with transaction.atomic():
        if Borrador.objects.de(pyme_id).filter(alerta=alerta).exists():
            raise Conflicto("Ya existe un borrador para esta alerta.")
        try:
            borrador = Borrador.objects.create(
                pyme=alerta.pyme, maquina=alerta.maquina, alerta=alerta, repuesto=repuesto,
                descripcion=repuesto.nombre, cantidad=cantidad, monto=monto, estado="pendiente",
                creado_por_tipo="cuenta_de_servicio", creado_por="SA-02",
            )
        except IntegrityError:
            raise Conflicto("Ya existe un borrador para esta alerta.") from None
        registrar_evento(
            pyme=alerta.pyme, cuenta_servicio="SA-02", accion="crear borrador por agente",
            referencia=f"borrador:{borrador.pk}", traza_id=traza_id,
        )
        from aplicaciones.notificaciones.casos_de_uso import notificar_a_administradores
        notificar_a_administradores(pyme=alerta.pyme, tipo="borrador", titulo="Borrador pendiente de aprobacion", borrador=borrador)
    return borrador
