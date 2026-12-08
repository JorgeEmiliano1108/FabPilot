"""Decidir un borrador (RF-09, RF-11; DT-37, DT-38). El caso de uso no sabe de HTTP: la vista traduce sus excepciones.

Todo ocurre en una sola transacción y con la fila bloqueada: el estado, la decisión y la entrada de bitácora se escriben juntos o no se escribe nada.
`select_for_update` hace que una segunda decisión simultánea espere a que termine la primera y la encuentre ya decidida (`TransicionInvalida`);
la restricción única de `Aprobacion` queda como último respaldo en la base."""
from django.db import transaction

from aplicaciones.bitacora.models import Entrada

from .estados import Estado, decidir
from .models import Aprobacion, Borrador


class BorradorNoEncontrado(Exception):
    """No existe en la PYME de quien decide (un borrador de otra PYME tampoco existe para él, RF-02)."""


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
        Entrada.objects.create(pyme=borrador.pyme, actor_tipo=Entrada.ActorTipo.PERSONA, usuario=usuario,
                               tipo=Entrada.Tipo.DECISION_BORRADOR,
                               accion=f"{decision.value} borrador", referencia=f"borrador:{borrador.pk}")
    return borrador
