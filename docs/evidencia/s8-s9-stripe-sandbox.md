# Evidencia de S8/S9 · Stripe sandbox

Fecha: 2026-12-05. ADR 0046/0053. Issues 34 y 35.

## Funcionalidad

- `POST /api/v1/borradores/{id}/pago/` solo R-01 y solo con Borrador aprobado; 409 si no lo está.
- La Checkout Session se crea en C-03 con `mode=payment`, MXN e importe leído del Borrador (`monto * 100`). El cuerpo del cliente no puede fijar importe ni moneda.
- Idempotencia `borrador-{id}-pago-v1`: una segunda llamada devuelve el mismo pago y la misma URL.
- `POST /api/webhooks/stripe/` sin sesión: firma HMAC-SHA256 sobre `timestamp.cuerpo`, tolerancia de 300 s y tabla `EventoStripe` para replay.
- Eventos procesados: `checkout.session.completed` con `payment_status=paid`, `checkout.session.expired` y `checkout.session.async_payment_failed`. Importe o moneda distintos marcan `fallido` y dejan Bitácora.
- Clave `sk_live_` rechazada mientras `STRIPE_MODO=test`. Sin PAN, sin Stripe.js y sin campos de tarjeta en la app.
- La app muestra «Pagar en modo de prueba» solo en Borradores aprobados de R-01, con resumen y aviso «no se hará ningún cargo»; abre el checkout hospedado.

## Seguridad comprobada

| Prueba | Resultado |
|---|---|
| Borrador sin aprobar | 409 |
| R-04 / otra PYME | 403 / 404 |
| Importe manipulado en el cuerpo | Se ignora; se usa el de la base |
| Firma inválida | 400 |
| Evento repetido | 200 sin cambio de estado |
| Importe distinto en el evento | `fallido` |
| Clave live en sandbox | RuntimeError |
| Campos de tarjeta en la app | Ausentes (AUD-15) |

## Ejecución

- Núcleo: `750 passed`.
- Flutter: `231 passed`, `flutter analyze` sin issues.
- Dispositivo `ZY22FWT7TP`: AUD-01…04 y AUD-11…15 → **9/9 en verde**.
- Arquitectura, trazabilidad (34 requisitos), contratos congelados y `generar-seguridad.py --comprobar` (23 archivos): OK.

## Límite HITL

No se ejecutó un pago real contra Stripe: se necesita la cuenta sandbox y los secretos `stripe_clave_secreta` / `stripe_secreto_webhook`. El quadlet de Django los monta pero deja `STRIPE_SANDBOX_HABILITADO=false` hasta que el responsable los entregue y verifique el webhook. Con las claves de prueba, el flujo queda listo para ejecutar la tarjeta `4242 4242 4242 4242`.
