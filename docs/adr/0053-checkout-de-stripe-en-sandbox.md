# Stripe sandbox usa Checkout Session y un webhook con firma verificada

Estado: sustituida por el ADR 0069 (2026-12-26). Antes aceptada (2026-12-04). Refina el ADR 0046.

**Contexto.** El ADR 0046 fijó pago de prueba, importe del servidor y checkout hospedado. Un `PaymentIntent` directo exige campos de tarjeta en la app o Stripe.js, lo cual contradice “checkout hospedado”. La implementación correcta es una Checkout Session; Stripe crea el PaymentIntent a partir de ella.

**Decisión.**
1. C-03 crea una **Checkout Session** de pago único en modo `test`, con `amount` y `currency` leídos del Borrador aprobado en base de datos. El cuerpo del cliente no puede fijar importe, moneda ni repuesto.
2. La app solo abre `checkout_url` y vuelve por deep link; no tiene campos de tarjeta, clave publicable ni Stripe.js.
3. Endpoint público `POST /api/webhooks/stripe/` con verificación de firma sobre el cuerpo crudo, tolerancia de 300 s y tabla de `event_id` para rechazar replay. Eventos: `checkout.session.completed` con `payment_status=paid`, `checkout.session.expired` y `checkout.session.async_payment_failed`.
4. Idempotencia por `borrador-{id}-pago-v1`; una sesión pendiente se reutiliza; un evento repetido responde 200 sin cambiar estado. Si el importe del evento no coincide con el Borrador, se marca fallido y se alerta.
5. Claves en secretos Podman. Se rechaza `sk_live_` mientras `STRIPE_MODO=test`. Sin PAN ni claves en logs.
6. El recibo se escribe en Bitácora con actor humano. Ningún agente tiene puerto de pago.

**Riesgo aceptado.** El sandbox no valida fiscalidad, reembolsos ni controles de dinero real. El contrato queda listo para cambiar de entorno sin tocar dominio ni UI.

**Consecuencias.** Modelo `PagoDePrueba`, adaptador de salida hacia Stripe, webhook, flag `STRIPE_SANDBOX_HABILITADO`, textos de modo de prueba y pruebas de aprobación, monto, firma, replay y clave live.

**Alternativas descartadas.** PaymentIntent con Stripe.js; tarjetas guardadas; pago desde el chat; Stripe en producción dentro de esta entrega.
