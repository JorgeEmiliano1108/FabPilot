# Enmienda al ADR 0048: outbox durable de diagnósticos

Estado: aceptada (2026-12-06). Enmienda `docs/adr/0048-diagnostico-asincrono-y-timeouts-alineados.md`: sustituye su riesgo aceptado (“no se promete durabilidad de la ejecución”) por el diseño siguiente.

**Contexto.** El ADR 0048 movió el grafo a un `ThreadPoolExecutor` dentro de C-04. Si el contenedor se reiniciaba, el trabajo en memoria desaparecía y el watchdog de C-03 cerraba el Diagnóstico como `Incompleto`: la persona veía un estado final aunque nadie hubiera terminado el análisis. El riesgo era real y ya no es aceptable.

**Decisión.**
1. El `Diagnostico` de C-03 es la fila durable del outbox. Añade `intentos`, `disponible_en` y `bloqueado_hasta`; migración `alertas/0007`.
2. `POST /api/interno/v1/diagnosticos/reclamar/` entrega una fila `en_proceso` con `SELECT … FOR UPDATE SKIP LOCKED` y un lease de 90 s. Dos workers no pueden llevarse la misma fila. SA-02 con `pyme=0` es el ámbito de plataforma del worker; el token de escritura del resultado sigue llevando la PYME real.
3. `POST /api/interno/v1/diagnosticos/liberar/` devuelve la fila al outbox con espera de `30 s × intentos` si el worker falla; tras 3 intentos la marca `Incompleto`. Solo el poseedor del lease puede liberarla (409 si venció).
4. C-04 ejecuta el worker detrás de `OUTBOX_DURABLE=true`, activo en el Quadlet. Apagado por defecto en pruebas y en despliegues heredados; la petición `POST /v1/diagnosticos` mantiene su 202 y su lanzador actual.
5. El worker reutiliza `EjecutarDiagnostico` y `RegistroDeDiagnosticos`: no hay una segunda definición del grafo ni de la persistencia. Un reintento no sobrescribe un resultado final (ADR 0043).

**Riesgo residual.** La ejecución es *at-most-once por lease* y *at-least-once por reintento*: si el proceso muere justo después de persistir en C-03 pero antes de liberar, el lease vence y el trabajo se repite; el primer resultado gana, por lo que no hay duplicados visibles. El watchdog de 90 s sigue como red de seguridad para filas que ningún worker reclama.

**Consecuencias.** Matriz §4.1/§6.2, contrato OpenAPI, `pruebas/trazabilidad.sh`, suites de C-03 y C-04. CQ: una fila En proceso reclamada tras simular reinicio y una distribución concurrente sin dos ejecuciones.

**Alternativas descartadas.** Cola en C-04 (se pierde con el contenedor); Redis/RabbitMQ (infraestructura nueva fuera de alcance); watchdog que reintente sin lease (dos workers ejecutarían lo mismo).
