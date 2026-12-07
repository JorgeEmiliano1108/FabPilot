# El diagnóstico se acepta y termina en segundo plano

Estado: aceptada (2026-12-01). F1.

**Contexto.** `POST /v1/diagnosticos` de C-04 es síncrono: no responde hasta que acaba el grafo (tope de 60 s, dos modelos NIM de 15 s cada uno). C-05 lo llama en línea dentro del lote con `timeout=5.0`; cuando NIM tarda más, C-05 registra `error_de_red` y sigue, mientras C-04 termina después y persiste el diagnóstico. La persona ve «En proceso» sin saber si falló y el lote se retrasa hasta 5 s por alerta. Añadir RAG aumentaría el tiempo de recuperación y empeoraría el desajuste.

**Decisión.**
1. `POST /v1/diagnosticos` devuelve **202** con `traza_id`, `alerta_id` y `estado: en_proceso` en cuanto se acepta; el grafo se ejecuta en un `ThreadPoolExecutor` detrás de un puerto de lanzamiento inyectable, para que las pruebas puedan observar la llamada sin ejecutarla.
2. C-03 crea el **Diagnóstico** en `en_proceso` al crear la Alerta (SA-03), dentro de la misma transacción que la Notificación. Así P-10 tiene un estado real desde el primer momento y no infiere “en proceso” de un objeto ausente.
3. C-04 informa de etapas verdaderas mediante `RegistroDeDiagnosticos.informar_etapa`: `leyendo_datos`, `redactando`, `persistiendo`. El modelo nunca decide la etapa; se emite en los puntos reales del caso de uso.
4. `POST /api/interno/v1/diagnosticos/progreso/` actualiza `etapa` y `traza_id` solo sobre un Diagnóstico `en_proceso` de la PYME del token; un resultado final no puede volver atrás. Mismo token SA-02 y alcance `diagnosticos:crear`.
5. El watchdog de C-03 marca `incompleto` los Diagnósticos `en_proceso` con más de 90 s desde su creación. C-05 ya no necesita esperar: conserva el `traza_id` del 202. Un reintento sigue siendo idempotente por Alerta; el primer resultado final gana.
6. No se hace streaming de tokens: el JSON parcial no es útil y filtraría razonamiento. Se muestra progreso por etapas, no caracteres.

**Riesgo aceptado (enmendado el 2026-12-06).** El hilo en segundo plano vive en el proceso de C-04: si el contenedor se reinicia, el trabajo se perdía y el watchdog cerraba el estado como `Incompleto`. **Esta parte queda sustituida** por `docs/adr/0061-outbox-durable-de-diagnosticos.md`: el `Diagnostico` de C-03 pasa a ser una fila durable con lease e intentos, y C-04 recupera el trabajo tras el reinicio. El resto del ADR (202, etapas reales, sin streaming, watchdog de seguridad) sigue vigente.

**Consecuencias.** Cambio de estado en `alertas`, campo `etapa`, endpoint interno de progreso, puerto de lanzamiento, app con etapa visible y pruebas de tiempo de respuesta, negación por cuenta/PYME, no regresión de estado y watchdog.

**Alternativas descartadas.** Subir el timeout de C-05 a 60 s (mantiene el lote bloqueado); streaming SSE del modelo (JSON parcial y más superficie); inferir el estado en la app (dos contratos distintos).
