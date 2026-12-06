# Agent briefs · Ola 4

Fecha: 2026-12-05. Padre: `docs/PRD-ola4.md`. Estado: `needs-triage`.

Estos briefs no crean un backlog paralelo: cada uno referencia el issue existente en `.scratch/backend-v0.2/issues/` cuando lo hay. `.scratch/` está ignorado por git, así que este archivo es el registro versionado. Publicar en el tracker local tras la aprobación de la granularidad.

## WP-01 · Integrar las ramas en `main`

- **Tipo:** AFK
- **Bloqueado por:** ninguno
- **Historias cubiertas:** 17, 21
- **Issue existente:** `01-integrar-areas-en-main`

### What to build

Que `main` contenga la app auditada y las capacidades de observabilidad. `area/app` divergía 51/0 de `main` (fast-forward, 0 conflictos) y `area/observabilidad` 57/15, con 33 archivos en conflicto. ADR 0056: se absorben capacidades, no linaje.

### Acceptance criteria

- [x] `main` contiene `area/app` por fast-forward desde `1cb173f` (WP-01a).
- [x] `pruebas/integracion_de_ramas.sh` pasa midiendo capacidades, no ancestralidad (WP-01b).
- [x] `pruebas/seguridad/paridad_ci.sh`, `pruebas/trazabilidad.sh` y `pruebas/contratos_congelados.sh` pasan sobre `main`.
- [x] `cd app && flutter analyze && flutter test` pasa sobre `main` (236 pruebas).
- [x] `pruebas/ejecutar_nucleo.sh -q` pasa sobre `main` (757 pruebas).
- [x] No hay marcadores de conflicto ni historial reescrito.

### Blocked by

None - se ejecutó de inmediato.

### Rollback

WP-01a: `git -C <worktree-main> reset --hard 1cb173f` (solo si nadie más ha avanzado `main`). WP-01b: revertir los cuatro commits por capacidad; nunca reescribir historia compartida.

**Estado:** implementado el 2026-12-05. WP-01b se entregó en cuatro rebanadas: S1 log JSON en C-02, S2 secretos sobre tmpfs, S3 firma de release y `API_URL`, S4 saneado de `kid` y auditoría del 429. `area/observabilidad` queda absorbida en `77927ba`.

## WP-02 · Reconciliar verdad documental

- **Tipo:** AFK
- **Bloqueado por:** WP-01
- **Historias cubiertas:** 15, 16
- **Issue existente:** `02`, `03`, `09`–`13`, DT-19/23/16

### What to build

Que ningún issue `closed` ni ninguna deuda «Hecha» contradiga el código. Incluye reabrir los issues 09–13, corregir DT-19, DT-23, DT-16, DT-02, DT-47 y DT-59, y retirar DT-19/DT-23 de la regla de cierre.

### Acceptance criteria

- [ ] `pruebas/estado_del_backlog.sh` pasa con y sin `.scratch/`.
- [ ] El registro versionado `docs/evidencia/fase0-backlog.md` refleja los estados nuevos.
- [ ] Ninguna fila de `docs/deuda-tecnica.md` declara hecha una brecha sin evidencia.

### Blocked by

WP-01 (para que la verdad se mida sobre `main`).

### Rollback

Revertir el commit de documentación.

## WP-03 · Persistir el riesgo

- **Tipo:** AFK
- **Bloqueado por:** WP-01, WP-02
- **Historias cubiertas:** 1, 4
- **Issue existente:** `24-modelo-persistido`
- **Decisión:** ADR 0055

### What to build

Que C-05 guarde el último puntaje por PYME y máquina en su propio almacenamiento y lo recupere tras un reinicio. El adaptador en memoria queda para pruebas y desarrollo.

### Acceptance criteria

- [ ] Test de contrato con el adaptador de persistencia: guardar, recrear el adaptador y leer el mismo puntaje.
- [ ] El arranque de producción no inyecta el adaptador en memoria.
- [ ] Existen contenedor y volumen dedicados al riesgo.
- [ ] `DT-19` se cierra con evidencia.

### Blocked by

WP-01, WP-02.

### Rollback

Volver al adaptador en memoria solo en desarrollo; retirar el contenedor. Base nueva, sin migración destructiva.

**Estado:** implementado el 2026-12-05; `pruebas/ejecutar_servicio.sh ms-prediccion` → 109 passed, con contrato Postgres de 9 pruebas.

## WP-04 · Disparar el lote cada 15 minutos

- **Tipo:** AFK
- **Bloqueado por:** WP-03
- **Historias cubiertas:** 2, 3, 4
- **Issue existente:** `25-disparo-y-registro-predicciones`
- **Decisión:** ADR 0055

### What to build

Que un temporizador externo llame a un endpoint interno de C-05 y que cada evaluación deje un registro auditable.

### Acceptance criteria

- [ ] Test de integración: la llamada al endpoint invoca el lote y escribe un registro por máquina.
- [ ] Temporizador Quadlet con cadencia de 15 minutos; cron de Render solo para demo.
- [ ] Idempotencia por ventana: sin alertas duplicadas.
- [ ] P-I04 medido; si no hay medición, se reporta como no verificado.
- [ ] `DT-23` se cierra con evidencia.

### Blocked by

WP-03 (el lote necesita un almacén real para registrar).

### Rollback

Detener el temporizador y retirar la clave `lote_clave`; el endpoint sigue disponible de forma manual pero sin disparo automático.

**Estado:** implementado el 2026-12-05; 4 pruebas nuevas en C-03, 116 en C-05, `pruebas/seguridad/temporizador.sh` en verde. Queda medir P-I04 (CQ-03).

## WP-05 · Correlación en el borde

- **Tipo:** AFK
- **Bloqueado por:** WP-01
- **Historias cubiertas:** 7
- **Issue existente:** nuevo (observabilidad)

### What to build

Que el proxy genere y propague `X-Request-ID` y descarte la cabecera del destino.

### Acceptance criteria

- [ ] `pruebas/seguridad/correlacion.sh` pasa.
- [ ] `nginx -t` sobre la plantilla renderizada pasa.
- [ ] El ID aparece en las tres ubicaciones y en las respuestas de error.

### Blocked by

WP-01.

### Rollback

Retirar las directivas; los servicios siguen generando el ID por sí mismos.

**Estado:** implementado en `area/app` el 2026-12-05; queda verificarlo tras la integración de WP-01.

## WP-06 · Interruptor del Asistente

- **Tipo:** AFK
- **Bloqueado por:** WP-01
- **Historias cubiertas:** 8
- **Issue existente:** `26-interruptor-de-agentes`

### What to build

Que una configuración de arranque detenga el grafo sin redesplegar, devuelva un estado explícito y lo deje en la traza.

### Acceptance criteria

- [x] Test por estado con el interruptor apagado: sin ejecución del grafo, estado `deshabilitado`, traza escrita.
- [x] `/salud` sigue respondiendo con `agentes_habilitados`.
- [x] `DT-44` se cierra con evidencia.

### Blocked by

WP-01 (resuelto).

### Rollback

Escribir `true` en `/run/secrets/agentes_habilitados`; retirar la rama.

**Estado:** implementado el 2026-12-05. `AGENTES_HABILITADOS_FILE` se lee en cada petición, cubre diagnóstico y conversación, deja `evento=agente_deshabilitado` en `trazas`. 3 pruebas nuevas en C-04 (206 pasadas) y `pruebas/seguridad/interruptor.sh` en verde. Runbook: `docs/operacion/interruptor-agentes.md`.

## WP-07 · Clave de NIM rotatable

- **Tipo:** HITL
- **Bloqueado por:** WP-01
- **Historias cubiertas:** 9
- **Issue existente:** `11`, DT-83

### What to build

Que la clave de NIM se entregue como archivo de secreto y no se materialice en un directorio temporal, con runbook de rotación.

### Acceptance criteria

- [x] `pruebas/seguridad/p_s13_secretos_nim.sh` no encuentra `/tmp/nim_api_key` en Render.
- [x] Sin clave en el entorno del hijo ni en logs: se entrega por pipe (`/dev/stdin`) y se borra antes de `fork`.
- [ ] Rotación ejecutada por Seguridad y registrada. **HITL pendiente.**

### Blocked by

WP-01 (resuelto); HITL de Seguridad (dueño y ventana) solo para la rotación.

**Estado:** Parte técnica implementada el 2026-12-05; `DT-83` sigue abierta únicamente por la rotación. Queda decidir el runbook de rotación y la ventana.

### Rollback

Entrypoint anterior; rotar la clave.

## WP-08 · Sincronización de paros

- **Tipo:** AFK
- **Bloqueado por:** WP-01
- **Historias cubiertas:** 5, 6, 20
- **Issue existente:** `16-sincronizacion-idempotente`

### What to build

Que el núcleo acepte un lote de paros con identificadores de cliente, marcas de captura y recepción y reglas de conflicto; que la app use el lote con respaldo por paro.

### Acceptance criteria

- [x] Test con UUID duplicado: sin duplicados y resultado explícito por paro.
- [x] Aislamiento por PYME y roles (R-04 únicamente).
- [x] Contrato Dart deja de estar «propuesto».
- [x] `DT-16` se cierra con evidencia.

### Blocked by

WP-01 (resuelto).

### Rollback

Retirar la acción `sincronizar` y restaurar el enviador por paro; los paros ya creados quedan intactos (UUID idempotente).

**Estado:** implementado el 2026-12-05. `POST /api/v1/paros/sincronizar/` acepta hasta 100 paros con UUID, `captured_at` y `received_at`, aplica las reglas de la Matriz §3.3 (servidor prevalece, cierre doble en Bitácora, reloj desfasado a revisión) y devuelve un resultado por UUID. La app envía un solo lote; `revision` y `error` **no** se marcan como sincronizados para no perder el registro. 8 pruebas en C-03 y 15 en la app.

## WP-09 … WP-14 · Endurecimiento y arquitectura

- **WP-09** · Matriz de denegación completa — AFK — issue `17` — historias 11, 21 — bloqueado por WP-08.
- **WP-10** · Secretos, firma, paginación y Semgrep — AFK — issues `10`, `11` — historias 10, 18 — bloqueado por WP-07.
- **WP-11** · Rechazos sin fila por evento — AFK — DT-58 — historia 13 — bloqueado por WP-04.
- **WP-12** · Simulador y red interna — AFK — issue `09` — historia 14 — bloqueado por WP-06.
- **WP-13** · Tablero y notificaciones — AFK — issues `20`, `21` — historia 12 — bloqueado por WP-09.
- **WP-14** · Defensa de inyección con NIM real — HITL — DT-70 — historia 24 — bloqueado por D-05 y por la evaluación con NIM real.

Cada uno conserva la estructura de brief del template: *What to build*, *Acceptance criteria*, *Blocked by* y *Rollback*, y se publicará por separado cuando se apruebe esta granularidad.

**Estado 2026-12-06:** WP-09, WP-10 (issues 10 y 11), WP-11, WP-12 y WP-13 implementados y verificados en local. El tablero RF-10 se reabrió por decisión del responsable con ADR 0059; RF-25 (O-01…O-04) sigue fuera. Quedan H3 (TLS interno), H4 (evaluación con NIM real), la Ola 5 (outbox durable y enmienda de ADR 0048) y la corrida de GitHub, que requiere push autorizado.
