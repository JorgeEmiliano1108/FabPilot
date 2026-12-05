"""S8/S9 · Caso de uso del Pago de prueba. Importe del servidor y webhook idempotente."""
from django.apps import apps
from django.db import IntegrityError, transaction

from nucleo_comun.entorno import leer

from . import cliente


def modelo(nombre):
    app, nombre = nombre.split(".")
    return apps.get_model(app, nombre)


def crear_pago(borrador, usuario) -> tuple[object, bool]:
    if borrador.estado != "aprobado":
        raise ValueError("El Borrador debe estar aprobado antes de preparar un pago.")
    Pago = modelo("pagos.PagoDePrueba")
    clave = leer("STRIPE_CLAVE_SECRETA", obligatorio=True)
    cliente.verificar_clave(clave, leer("STRIPE_MODO", "test"))
    idempotencia = f"borrador-{borrador.pk}-pago-v1"
    previo = Pago.objects.sin_filtro_de_pyme().filter(borrador=borrador).first()
    if previo is not None:
        return previo, False
    sesion = cliente.crear_sesion(borrador, clave, idempotencia)
    with transaction.atomic():
        pago = Pago.objects.create(
            pyme=borrador.pyme, borrador=borrador, creado_por=usuario,
            importe_centavos=sesion["importe_centavos"], moneda=sesion["moneda"],
            idempotency_key=idempotencia, checkout_session_id=sesion["id"],
            checkout_url=sesion["url"], payment_intent_id=sesion.get("payment_intent", ""),
        )
    Entrada = modelo("bitacora.Entrada")
    Entrada.objects.create(
        pyme=borrador.pyme, actor_tipo=Entrada.ActorTipo.PERSONA, usuario=usuario,
        accion="preparar pago de prueba", referencia=f"pago:{pago.pk} borrador:{borrador.pk}",
    )
    return pago, True


def procesar_evento(evento: dict) -> str:
    """Devuelve `nuevo`, `duplicado`, `desconocido` o `fallo`."""
    Evento = modelo("pagos.EventoStripe")
    Pago = modelo("pagos.PagoDePrueba")
    evento_id = str(evento.get("id") or "")
    if not evento_id:
        return "fallo"
    try:
        with transaction.atomic():
            Evento.objects.create(event_id=evento_id)
    except IntegrityError:
        return "duplicado"

    objeto = (evento.get("data") or {}).get("object") or {}
    tipo = evento.get("type")
    pago = Pago.objects.sin_filtro_de_pyme().filter(checkout_session_id=objeto.get("id", "")).first()
    if pago is None:
        return "desconocido"
    if tipo == "checkout.session.completed" and objeto.get("payment_status") == "paid":
        if (int(objeto.get("amount_total", -1)) != pago.importe_centavos
                or str(objeto.get("currency", "")).lower() != pago.moneda):
            pago.estado = Pago.Estado.FALLIDO
        else:
            pago.estado = Pago.Estado.PAGADO
            pago.payment_intent_id = str(objeto.get("payment_intent") or pago.payment_intent_id)
    elif tipo == "checkout.session.expired":
        pago.estado = Pago.Estado.EXPIRADO
    elif tipo == "checkout.session.async_payment_failed":
        pago.estado = Pago.Estado.FALLIDO
    else:
        return "desconocido"
    pago.save(update_fields=["estado", "payment_intent_id", "actualizado_en"])
    Entrada = modelo("bitacora.Entrada")
    Entrada.objects.create(
        pyme=pago.pyme, actor_tipo=Entrada.ActorTipo.PERSONA, usuario=pago.creado_por,
        accion=f"pago de prueba {pago.estado}", referencia=f"pago:{pago.pk} borrador:{pago.borrador_id}",
    )
    return "nuevo" if pago.estado != Pago.Estado.FALLIDO else "fallo"
