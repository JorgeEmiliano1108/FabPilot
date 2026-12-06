# El riesgo se persiste en `pg-riesgo` y lo dispara un temporizador externo

Estado: aceptada (2026-12-05) para la Ola 4.

**Contexto.** ADR 0014 decidió que la inferencia corre en el servidor por lotes y la dispara un temporizador externo, pero no fijó dónde vive el puntaje ni qué dispara el lote. El árbol actual contradice la documentación: `servicios/ms-prediccion/src/ms_prediccion/arranque/principal.py:19` inyecta `AlmacenEnMemoria` incluso en `_sobre_http` (producción), `principal.py:58` construye `EvaluarLote` sin que nadie lo invoque, la API solo publica `/salud` y `/riesgo`, y `infra/quadlet/` no contiene `postgres-riesgo` ni `.timer`. `DT-19` y `DT-23` figuran como cerradas sin que el código lo respalde.

**Decisión.**

1. C-05 persiste el último puntaje por `(pyme_id, maquina_id)` en un contenedor PostgreSQL propio, `postgres-riesgo`, detrás del puerto `AlmacenDeRiesgo` que ya existe. El adaptador en memoria queda restringido a pruebas y desarrollo, igual que en los otros servicios.
2. No se reutiliza `pg-nucleo` ni `pg-telemetria`: cada servicio es dueño de su base (C-07, C-08 y C-11 ya siguen ese patrón). Compartir la base acoplaría el esquema de riesgo al de C-03 y borraría la frontera que el resto del sistema respeta.
3. El lote lo dispara un temporizador externo Quadlet (`OnCalendar=*:0/15`) que llama a un endpoint interno idempotente de C-05. Render puede usar un cron con el mismo endpoint solo para la demo; ningún proceso de C-05 lleva un bucle propio.
4. Cada evaluación deja un registro auditable (`RegistroDePredicciones`) con ventana, puntaje, umbral y resultado. El plazo de 60 s se mide con P-I04 antes de optimizar; mientras no haya medición, se reporta como no verificado.
5. El trabajo asíncrono con `ThreadPoolExecutor` sigue vigente en esta ola. El outbox durable y la enmienda de ADR 0048 se revisan en la Ola 5, con evidencia de pérdida real.

**Alternativas descartadas.** Reutilizar `pg-nucleo` (acoplamiento de esquemas y de propiedad); persistir en `pg-telemetria` (mezcla lecturas con decisiones); un bucle `sleep` dentro de C-05 (contradice ADR 0014 y pierde estado al reiniciar); dar por hecho el disparo porque `EvaluarLote` esté construido.

**Consecuencias.** Nuevos `infra/quadlet/postgres-riesgo.container`, volumen y adaptador `AlmacenPostgres`; `_sobre_http` deja de usar el almacén en memoria; `DT-19` y `DT-23` pasan de «Hecha» a abiertas hasta que haya prueba y evidencia.
