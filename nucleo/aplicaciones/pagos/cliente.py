"""Adaptador HTTP hacia Stripe (ADR 0053). Sin SDK, sin PAN y con Idempotency-Key."""
from typing import Any
import hashlib
import hmac
import json
import time
import urllib.parse
import urllib.request

from nucleo_comun.entorno import leer

URL = "https://api.stripe.com/v1"


def verificar_clave(clave: str, modo: str) -> None:
    if not clave:
        raise RuntimeError("Falta STRIPE_CLAVE_SECRETA.")
    if modo == "test" and not clave.startswith("sk_test_"):
        raise RuntimeError("Stripe sandbox rechaza una clave live (modo de prueba).")


def crear_sesion(borrador: Any, clave: str, idempotency_key: str) -> dict[str, Any]:
    """El importe y la moneda salen del Borrador; el cliente no puede fijarlos."""
    verificar_clave(clave, leer("STRIPE_MODO", "test"))
    importe = int(borrador.monto * 100)
    exito = leer("STRIPE_URL_EXITO", "fabpilot://pago/exito") + "?session_id={CHECKOUT_SESSION_ID}"
    cancelado = leer("STRIPE_URL_CANCELADO", "fabpilot://pago/cancelado")
    datos = {
        "mode": "payment",
        "success_url": exito,
        "cancel_url": cancelado,
        "client_reference_id": f"borrador:{borrador.pk}",
        "metadata[borrador_id]": str(borrador.pk),
        "line_items[0][quantity]": "1",
        "line_items[0][price_data][currency]": "mxn",
        "line_items[0][price_data][unit_amount]": str(importe),
        "line_items[0][price_data][product_data][name]": borrador.descripcion[:120],
    }
    peticion = urllib.request.Request(
        URL + "/checkout/sessions", data=urllib.parse.urlencode(datos).encode(), method="POST",
        headers={"Authorization": f"Bearer {clave}", "Idempotency-Key": idempotency_key,
                 "Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(peticion, timeout=20.0) as respuesta:
        sesion = json.loads(respuesta.read())
    return {"id": sesion["id"], "url": sesion["url"],
            "payment_intent": sesion.get("payment_intent", ""), "importe_centavos": importe, "moneda": "mxn"}


def verificar_firma(cabecera: str, cuerpo: bytes, secreto: str) -> bool:
    if not secreto or not cabecera:
        return False  # sin secreto configurado no se acepta nada: un HMAC con clave vacía sería forjable
    instante, firmas = None, []
    for parte in cabecera.split(","):
        clave, _, valor = parte.partition("=")
        if clave.strip() == "t":
            try:
                instante = int(valor)
            except ValueError:
                return False
        elif clave.strip() == "v1":
            firmas.append(valor)
    if instante is None or not firmas:
        return False
    if abs(int(time.time()) - instante) > 300:
        return False
    esperada = hmac.new(secreto.encode(), str(instante).encode() + b"." + cuerpo, hashlib.sha256).hexdigest()
    # Durante la rotación del secreto Stripe manda varias `v1`: vale cualquiera que coincida.
    return any(hmac.compare_digest(esperada, firma) for firma in firmas)
