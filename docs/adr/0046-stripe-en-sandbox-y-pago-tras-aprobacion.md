# Stripe se integra en sandbox y solo después de aprobar el Borrador

Estado: sustituida por el ADR 0069 (2026-12-26). Antes aceptada (2026-12-01). Post-MVP (F5).

**Contexto.** La Matriz §1.2 y §9.5 excluyen el pago real y el agente que paga: el Asistente de IA propone, una persona decide. Habilitar dinero real exige fiscalidad, reembolsos, soporte y alcance PCI que no caben en esta entrega. Mostrar un botón de pago antes de la aprobación mezcla dos decisiones y aumenta la carga cognitiva y el riesgo de cargo involuntario.

**Decisión.**
1. F5 trabaja solo en **sandbox**, sin dinero real, y la interfaz lo dice: «Modo de prueba: no se hará ningún cargo».
2. El flujo es: Borrador aprobado por R-01 → acción secundaria «Pagar en modo de prueba» → resumen de repuesto, cantidad, importe y Máquina → checkout **hospedado por Stripe**. La app no tiene campos de tarjeta y el modelo nunca ve una clave ni un PAN.
3. El `PaymentIntent` lo crea C-03 con `amount` y `currency` leídos del Borrador en base de datos, `idempotency_key` derivada del Borrador, y la clave de API como secreto de Podman leído por archivo. El cuerpo del cliente no puede fijar el importe.
4. El webhook verifica la firma antes de tocar estado; un evento repetido no cambia el resultado. El recibo queda en la Bitácora con actor humano.
5. Ningún agente del grafo tiene un puerto de pago. No existe tools que apruebe, envíe ni pague (LLM06:2025, ASI02).

**Riesgo aceptado.** El sandbox no valida el proceso financiero real. Mitigación: el contrato y las pruebas quedan listas para un cambio de clave y entorno sin tocar dominio ni UI.

**Consecuencias.** Endpoint de pago en C-03, adaptador Stripe detras de un puerto de salida, verificación de webhook, texto de modo de prueba en `Textos`, y pruebas de «sin aprobación no hay intent», monto manipulado, firma inválida y replay.

**Alternativas descartadas.** Pagos reales en MVP; guardar tarjetas en la app; pasar la clave al LLM; dejar que el agente confirme la orden.
