"""S8/S9 · Caso de uso del Pago de prueba. Importe del servidor y webhook idempotente."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from django.apps import apps
from django.db import IntegrityError, transaction

from nucleo_comun.entorno import leer

from . import cliente

if TYPE_CHECKING:
    from aplicaciones.cuentas.models import Usuario
    from aplicaciones.ordenes.models import Borrador

    from .models import PagoDePrueba


def modelo(nombre: str) -> Any:
    """Resuelve «app.Modelo» al usarlo (sin importar la otra app al cargar este módulo). Devuelve la clase, sin tipo."""
    app, nombre = nombre.split(".")
    return apps.get_model(app, nombre)


class EventoInvalido(ValueError):
    """El cuerpo no tiene la forma de un evento de Stripe: no se registra nada."""


class EventoNoAplicable(RuntimeError):
    """El evento es válido pero su efecto aún no puede aplicarse: Stripe debe reintentar."""


TIPOS_QUE_APLICAN = {"checkout.session.completed", "checkout.session.expired", "checkout.session.async_payment_failed"}


def _entero(valor: Any) -> int:
    try:
        return int(valor)
    except (TypeError, ValueError):
        raise EventoInvalido("importe no convertible a entero") from None


def _efecto(Pago: type[PagoDePrueba], tipo: str, objeto: dict[str, Any], pago: PagoDePrueba) -> PagoDePrueba.Estado | None:
    """Estado que deja el evento en el Pago, o None si no cambia nada."""
    if tipo == "checkout.session.completed":
        if objeto.get("payment_status") != "paid":
            return None
        if (_entero(objeto.get("amount_total", -1)) != pago.importe_centavos
                or str(objeto.get("currency", "")).lower() != pago.moneda):
            return Pago.Estado.FALLIDO
        return Pago.Estado.PAGADO
    if tipo == "checkout.session.expired":
        return Pago.Estado.EXPIRADO
    return Pago.Estado.FALLIDO  # checkout.session.async_payment_failed


REINTENTABLES = {"cancelado", "expirado", "fallido"}


def _version(clave: str) -> int:
    try:
        return int(str(clave).rsplit("-v", 1)[1])
    except (IndexError, ValueError):
        return 0


def crear_pago(borrador: Borrador, usuario: Usuario) -> tuple[PagoDePrueba, bool]:
    if borrador.estado != "aprobado":
        raise ValueError("El Borrador debe estar aprobado antes de preparar un pago.")
    Pago = modelo("pagos.PagoDePrueba")
    clave = leer("STRIPE_CLAVE_SECRETA", obligatorio=True)
    cliente.verificar_clave(clave, leer("STRIPE_MODO", "test"))
    previo = Pago.objects.de(borrador.pyme).filter(borrador=borrador).first()
    if previo is not None and previo.estado not in REINTENTABLES:
        return previo, False
    # Una sesión nueva necesita una clave de idempotencia nueva: Stripe devolvería la anterior.
    idempotencia = f"borrador-{borrador.pk}-pago-v{_version(previo.idempotency_key if previo else '') + 1}"
    sesion = cliente.crear_sesion(borrador, clave, idempotencia)
    Entrada = modelo("bitacora.Entrada")
    try:
        with transaction.atomic():
            pago, creado = Pago.objects.de(borrador.pyme).select_for_update().get_or_create(
                borrador=borrador,
                defaults=dict(
                    pyme=borrador.pyme, creado_por=usuario,
                    importe_centavos=sesion["importe_centavos"], moneda=sesion["moneda"],
                    idempotency_key=idempotencia, checkout_session_id=sesion["id"],
                    checkout_url=sesion["url"], payment_intent_id=sesion.get("payment_intent", ""),
                ),
            )
            if not creado:
                if pago.estado not in REINTENTABLES:  # otra petición lo completó mientras se llamaba a Stripe
                    return pago, False
                pago.estado = Pago.Estado.PENDIENTE
                pago.idempotency_key = idempotencia
                pago.checkout_session_id = sesion["id"]
                pago.checkout_url = sesion["url"]
                pago.payment_intent_id = sesion.get("payment_intent", "")
                pago.save(update_fields=["estado", "idempotency_key", "checkout_session_id", "checkout_url",
                                         "payment_intent_id", "actualizado_en"])
            Entrada.objects.create(
                pyme=borrador.pyme, actor_tipo=Entrada.ActorTipo.PERSONA, usuario=usuario,
                accion="preparar pago de prueba", referencia=f"pago:{pago.pk} borrador:{borrador.pk}",
            )
    except IntegrityError:
        # Dos peticiones a la vez: la restricción única decide y la perdedora devuelve la ganadora.
        return Pago.objects.de(borrador.pyme).filter(borrador=borrador).first(), False
    return pago, True


def procesar_evento(evento: dict[str, Any]) -> str:
    """Devuelve `nuevo`, `duplicado`, `ignorado` o `fallo`.

    El evento y su efecto (pago y bitácora) se guardan en la MISMA transacción: si algo falla,
    el reintento de Stripe vuelve a empezar en vez de verse como duplicado (H-18).
    """
    if not isinstance(evento, dict):
        raise EventoInvalido("el evento no es un objeto")
    evento_id = str(evento.get("id") or "")
    if not evento_id:
        raise EventoInvalido("el evento no tiene id")
    datos = evento.get("data")
    objeto = datos.get("object") if isinstance(datos, dict) else None
    if not isinstance(objeto, dict):
        raise EventoInvalido("el evento no trae data.object")
    tipo = evento.get("type")
    if tipo not in TIPOS_QUE_APLICAN:
        return "ignorado"

    Pago = modelo("pagos.PagoDePrueba")
    Evento = modelo("pagos.EventoStripe")
    pago = Pago.objects.sin_filtro_de_pyme().filter(checkout_session_id=str(objeto.get("id") or "")).first()
    if pago is None:
        # Puede llegar antes que la fila del pago: la vista responde 5xx y Stripe reintenta (H-20).
        raise EventoNoAplicable("el Pago aún no existe")

    estado = _efecto(Pago, tipo, objeto, pago)
    if estado is None:
        return "ignorado"
    with transaction.atomic():
        try:
            Evento.objects.create(event_id=evento_id)
        except IntegrityError:
            return "duplicado"
        pago.estado = estado
        if estado == Pago.Estado.PAGADO:
            pago.payment_intent_id = str(objeto.get("payment_intent") or pago.payment_intent_id)
        pago.save(update_fields=["estado", "payment_intent_id", "actualizado_en"])
        Entrada = modelo("bitacora.Entrada")
        Entrada.objects.create(
            pyme=pago.pyme, actor_tipo=Entrada.ActorTipo.PERSONA, usuario=pago.creado_por,
            accion=f"pago de prueba {pago.estado}", referencia=f"pago:{pago.pk} borrador:{pago.borrador_id}",
        )
    return "fallo" if estado == Pago.Estado.FALLIDO else "nuevo"
