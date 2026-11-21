"""Crear una alerta desde C-05 (HU-05, RF-06; F-2, DT-16). El caso de uso no sabe de HTTP: la vista traduce sus excepciones.

Todo ocurre en una sola transacción: la alerta y su entrada de bitácora se escriben juntas o no se escribe nada (DT-37).
La PYME y el umbral los fija el núcleo, nunca el cuerpo (RF-02, RF-03): `pyme` sale del token de servicio y `umbral` de la máquina.
"""
import uuid

from django.db import transaction

from aplicaciones.bitacora.registrar import registrar_evento

from .models import Alerta


class MaquinaNoEncontrada(Exception):
    """La máquina no existe en la PYME del token (BOLA: otra PYME no existe para este emisor, RF-02/P-S02)."""


class AlertaInvalida(Exception):
    """El puntaje está fuera de [0,1] o no supera el umbral de la máquina (RF-06)."""

    def __init__(self, razon):
        self.razon = razon
        super().__init__(razon)


def crear_alerta(
    *, pyme_id, maquina_id, puntaje, modelo_version="", huella_datos="", lecturas_ids=None, traza_id="", alcance="alertas:crear"
) -> Alerta:
    """Crea la alerta si `puntaje` supera el umbral vigente de la máquina de `pyme`. Devuelve la alerta creada."""
    from aplicaciones.activos.models import Maquina
    from aplicaciones.pymes.models import Pyme
    from decimal import Decimal

    pyme = Pyme.objects.get(pk=pyme_id)

    try:
        puntaje = Decimal(str(puntaje))
    except (ValueError, TypeError):
        raise AlertaInvalida("puntaje") from None
    if not (Decimal("0") <= puntaje <= Decimal("1")):
        raise AlertaInvalida("puntaje")

    with transaction.atomic():
        try:
            maquina = Maquina.objects.de(pyme).get(pk=maquina_id)
        except (Maquina.DoesNotExist, ValueError, TypeError):
            raise MaquinaNoEncontrada(maquina_id) from None
        if puntaje <= maquina.umbral:
            raise AlertaInvalida("umbral")
        alerta = Alerta.objects.create(
            pyme=pyme,
            maquina=maquina,
            codigo=f"A-{uuid.uuid4().hex[:12]}",
            puntaje=puntaje,
            umbral=maquina.umbral,
            fecha=__import__("django.utils.timezone", fromlist=["now"]).now(),
            estado=Alerta.Estado.EN_PROCESO,
            creado_por_tipo="cuenta_de_servicio",
            creado_por="SA-03",
            modelo_version=modelo_version,
            huella_datos=huella_datos,
            lecturas_ids=list(lecturas_ids or []),
        )
        registrar_evento(
            pyme=pyme,
            cuenta_servicio="SA-03",
            accion="crear alerta por prediccion",
            referencia=f"alerta:{alerta.pk}",
            traza_id=traza_id or uuid.uuid4().hex,
        )
        from aplicaciones.notificaciones.casos_de_uso import notificar_a_administradores
        notificar_a_administradores(pyme=pyme, tipo="alerta", titulo="Nueva alerta en su maquina", alerta=alerta)
    return alerta
