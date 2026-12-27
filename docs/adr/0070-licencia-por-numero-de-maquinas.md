# ADR 0070: licencia por número de Máquinas

Estado: aceptada (2026-12-26).

**Contexto.** el producto se vende como licencia con 5 Máquinas, ampliable (DT-143, RF-36).

## Decisión

- La licencia son dos campos de la PYME: `limite_maquinas` (5 por defecto) y `licencia_vence` (sin fecha no vence).
- El núcleo la comprueba en las dos rutas de alta de Máquina, con la fila de la PYME bloqueada: dos altas simultáneas no la rebasan. La que excede recibe 409 con la causa.
- Solo frena altas nuevas. Nunca bloquea un Paro, la consulta ni el mantenimiento, y quien ya tiene más Máquinas las conserva.
- Solo el Administrador la cambia (`POST /api/observacion/v1/pymes/{id}/licencia/`), y queda en la bitácora de plataforma. Para decidirlo ve cuántas Máquinas tiene cada PYME, sin ningún otro dato de negocio.
- No hay cobro en la app: el pago se acuerda fuera de ella.

## Consecuencias

- Con la licencia vencida el cliente conserva su historial y sigue registrando Paros; la presión para renovar es solo no poder crecer.
- El vencimiento se compara con la fecha local del servidor; el día de vencimiento todavía permite altas.
