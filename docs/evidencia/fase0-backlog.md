# Evidencia de Fase 0 · Verdad del backlog y de la deuda

Fecha: 2026-12-05. Base: `area/app` @ `154cf8a`.

`.scratch/` está excluido por `.gitignore:67`, así que los cambios en el tracker local no llegan al repositorio. Este documento es el registro versionado de esa reconciliación; `pruebas/estado_del_backlog.sh` lo usa como fuente cuando los archivos de `.scratch/` no están presentes.

## Issues reabiertos

| Issue | Estado anterior | Estado nuevo | Motivo | Evidencia |
|---|---|---|---|---|
| 09 · Simulador y red de borde | `closed` | `needs-triage` | Cuatro criterios sin marcar; la bandera y la red siguen igual | `infra/quadlet/simulador.container:16`, `infra/quadlet/borde.network:3` |
| 10 · Tokens con `aud`/`iat` y `SIGNING_KEY` | `closed` | `needs-triage` | `SIGNING_KEY` no existe | `nucleo/config/settings.py` |
| 11 · Paginación, TLS y secretos | `closed` | `needs-triage` | Sin paginación; TLS y `pg_*` sin `mode=0400`; Semgrep con `--config auto` | `nucleo/config/settings.py:156`, `.github/workflows/seguridad-programada.yml:27` |
| 12 · Ingesta y enmascarado | `closed` | `needs-triage` | INSERT por rechazo vigente | `servicios/ms-telemetria/src/ms_telemetria/adaptadores/salida/repositorios.py:58` |
| 13 · `SECURITY.md` e incidentes | `closed` | `needs-triage` | No existe `SECURITY.md` ni simulacro | raíz del repositorio |

Los cinco pasan a categoría `bug` y estado `needs-triage`, con notas que siguen la plantilla de `skills-main/skills/engineering/triage/SKILL.md`. Ningún issue se cerró ni se publicó en un tracker externo.

## Deuda corregida en `docs/deuda-tecnica.md`

| DT | Antes | Ahora | Evidencia |
|---|---|---|---|
| DT-02 | «9 xfail hasta DT-16» | Hecha; el marcador no se usa | `nucleo/tests/test_alertas_internas.py:15` |
| DT-16 | Alertas y paros 501 | Solo sincronización de paros 501 | `nucleo/aplicaciones/internos/vistas.py:48-87`, `paros/vistas.py:186-189` |
| DT-19 | Hecha sin evidencia real | Hecha con `AlmacenPostgres` en producción | `adaptadores/salida/almacen_sql.py`, `principal.py:19`, `infra/quadlet/postgres-riesgo.container`; 109 pruebas de C-05 |
| DT-23 | Hecha sin disparo real | Hecha con temporizador, endpoint y registro | `infra/quadlet/ms-prediccion.timer`, `POST /v1/lote`, `GET /api/interno/v1/maquinas/`; 4 pruebas en C-03 y 116 en C-05 |
| DT-47 | Abierta | Hecha: allowlist implementada | `adaptadores/salida/allowlist.py` |
| DT-59 | Abierta | Parcial: resuelta en HTTP, vacía en memoria | `clientes_http.py:71-75`, `grafo_langgraph.py:104` |
| DT-11, DT-46, DT-58, DT-63, DT-64, DT-66, DT-67, DT-83 | Abiertas | Siguen abiertas, con evidencia de código | véase la fila correspondiente |

`DT-19` y `DT-23` se retiran de la lista «Cerrados hasta hoy» de la regla de cierre.

## Decisiones registradas

`docs/adr/0055-pg-riesgo-y-disparo-externo.md`: riesgo en contenedor propio, disparo por temporizador Quadlet (cron de Render solo para demo), outbox diferido a la Ola 5.

## CI de GitHub · primera corrida del PR

La primera corrida del PR `ola4-verdad-operativa` terminó en fallo en `gitleaks`: una huella `generic-api-key` en `pruebas/auditoria/app_auditoria.sh:43` era la clave fija de un Django desechable de CI. Se añadió **solo esa huella exacta** a `.gitleaksignore`, con justificación; no se excluyó la regla ni el archivo. `gitleaks` local vuelve a `no leaks found`. Semgrep terminó con 0 hallazgos (56 reglas, 314 archivos). La segunda corrida falló en Trivy: 14 HIGH en la imagen del proxy (Alpine) y 7 en cada imagen Debian por OpenSSL/zstd. Se actualizó el digest de `python:3.14-slim`, se amplió la actualización de paquetes (`libssl3t64`, `openssl`, `libzstd1`, `openssl-provider-legacy`) y se cambió `apk upgrade` por `apk update && apk upgrade -a` en el proxy. `pruebas/ci-local.sh --seguridad --solo trivy` y `base_de_imagenes.sh` en verde: 6 imágenes sin hallazgos CRITICAL/HIGH. El tercer run falló en `cabeceras_del_proxy.sh`: el proxy necesita la CA montada y `/run/secrets` como tmpfs para que `proxy_ssl_verify` pueda arrancar. La prueba ahora genera una CA y una hoja para `django`, levanta el destino falso por TLS y verifica las 7 cabeceras y los 404 disfrazados; en local termina en verde.

## Ola 5 · Outbox durable (ADR 0061, enmienda de 0048)

`Diagnostico` pasa a ser la fila durable con `intentos`, `disponible_en` y `bloqueado_hasta` (migración `alertas/0007`). `POST /api/interno/v1/diagnosticos/reclamar/` usa `SELECT … FOR UPDATE SKIP LOCKED` con lease de 90 s; `liberar/` devuelve la fila con espera `30 s × intentos` y la cierra como `Incompleto` tras 3 intentos. C-04 ejecuta el worker con `OUTBOX_DURABLE=true` y reutiliza `EjecutarDiagnostico` y `RegistroDeDiagnosticos`, sin segunda definición del grafo. Verificado con 6 pruebas de C-03 (incluidas carrera por lease, PYME ajena y agotamiento de intentos) y 3 del recuperador en C-04; contrato regenerado.

## H3/H4 · TLS interno y evaluación con NIM real (DT-08/70)

TLS servidor con CA local (ADR 0060): una hoja por proceso generada desde `certificados.sh`, los siete servidores con certificado, clientes que verifican la CA y proxy con `proxy_ssl_verify`. `pruebas/seguridad/tls_interno.sh` y `hardening_tls.sh` (`nginx -t`) en verde; las 6 suites de servicios siguen pasando. **Pendiente operativo:** rotar los certificados de la pila viva y capturar tráfico para demostrar que no hay texto claro.

La evaluación LLM01 con NIM real está preparada: `test_inyeccion_con_nim_real` lee la clave por `NIM_API_KEY_FILE` y `infra/scripts/evaluar-nim.sh` la monta desde el Podman secret. `pruebas/seguridad/evaluacion_nim.sh` verifica que el registro `docs/seguridad/evaluacion-nim-2026-12.md` declara honestamente que la corrida está **pendiente**: no se afirma conformidad sin clave rotada y ejecución real.

## WP-09/WP-13 · Matriz por acción y tablero de indicadores (DT-36/18)

La matriz de denegación cubre ahora **25 acciones** de §6.1 (cada una con ruta o exclusión declarada) y 71 rutas; `generar_matriz_de_acceso.py --comprobar` sigue en verde. El tablero RF-10 se reabrió con ADR 0059 y se entrega como `GET /api/v1/tablero/`, con cálculo puro en `activos/tablero.py`, `sin_datos` con valores `null`, BOLA 404 y rol R-01. La app añade el destino secundario y una pantalla que consume el endpoint. Verificado con 286 pruebas de matriz y tablero y 238 de Flutter; contrato regenerado.

## WP-10c/d/e/f · Paginación, secretos, Semgrep y limpieza (DT-64/66/67/73)

`PaginacionDelNucleo` fija `PAGE_SIZE=100` y `MAX_PAGE_SIZE=100`, ordena el queryset para que la página 2 sea estable y entrega `{count, results}`. La app acepta tanto la forma paginada como una lista plana para no romper una transición desplegada a medias; el contrato OpenAPI se regeneró. Todos los secretos montados en las 13 unidades pasan a `uid=<usuario del contenedor>,mode=0400`, y `montajes_de_claves.sh` lo comprueba para cada uno. Semgrep usa `p/python`, `p/django` y `p/dockerfile` con `--metrics=off` en los tres sitios que lo ejecutan. `limpiar-tokens.sh` ejecuta `flushexpiredtokens` como `migraciones_nucleo` con un timer diario.

## WP-11 · Rechazos agregados (DT-58)

`rechazo_agregado` agrupa por `(clave, motivo, minuto)` con `conteo`; `INSERT ... ON CONFLICT DO UPDATE` evita la carrera entre peticiones concurrentes. Una prueba de contrato verifica que 10 tokens malos dejan **una** fila con `conteo=10` y la prueba de integración los tres intentos → `conteo=3`. C-06: 102 pruebas en verde.

## WP-12 · Simulador y red de borde (DT-11/46)

`borde.network` pasa a `Internal=true`; el simulador cambia `--inseguro-dev` por `--ca /run/secrets/tls.crt` y monta el certificado del proxy. `certificados.sh` añade `DNS:proxy` al SAN, porque el `Exec` usa `https://proxy:8443`. `modo_de_produccion.sh` verifica los tres hechos y `simulador/tests/test_tls.py` exige `CERT_REQUIRED`. Queda una acción operativa: rotar el certificado de la pila viva para que el SAN nuevo esté presente.

## WP-10a/b · Firma separada y claims de servicio (DT-62/63)

`SIGNING_KEY` se lee de `DJANGO_SIGNING_KEY` (Podman secret `django_signing_key`, `mode=0400`) y alimenta `SIMPLE_JWT`; `test_signing_key.py` demuestra que un JWT de usuario no verifica con `SECRET_KEY`. Los tokens de servicio incorporan `aud` por destino, `iss`, `iat` y `jti`, y todo verificador exige los claims y `exp - iat ≤ 300`. El generador fija la audiencia de las copias de prueba de cada servicio y los emisores de C-03, C-04 y C-05 pasan el destino explícito. Verificado con 51 pruebas de libs, 206 de agentes (1 skip NIM real), 116 de predicción, 102 de telemetría, 13 de conocimiento y 14 de ingesta.

## H1 · Rotación de NIM (preparación, DT-83)

`docs/operacion/rotacion-nim.md` fija dueño, ventana, pasos en Podman y Render y revocación de la clave antigua. `infra/scripts/rotar-nim.sh` lee la clave **solo por stdin**, exige `--si`, usa `podman secret create --replace nim_api_key`, reinicia C-04 y comprueba el secreto montado sin imprimirlo. `pruebas/seguridad/rotacion_nim.sh` verifica que la clave por argumento se rechaza y que no hay `/tmp`, `export` ni volcado. **La rotación real sigue siendo HITL**: el script y el runbook están listos, pero nadie ha rotado la clave en el proveedor ni en Render.

## H2 · RPO/RTO y simulacro (DT-39 / D-30)

D-30 quedó fijado el 2026-12-06: **RPO 24 h / RTO 4 h**, retención de 7 copias diarias y 4 semanales. `respaldar.sh` pasó de cubrir `nucleo` y `telemetria` a las cuatro bases, con `fabpilot-respaldo.timer` (`OnCalendar=*-*-* 02:17:00`, `Persistent=true`). `restaurar.sh` elige ahora el init y el par de roles reales de cada base (`init-riesgo.sh`, `20-conocimiento.sh`).

Simulacro ejecutado contra la pila viva con `RESPALDO_BASES='nucleo telemetria conocimiento'`: 26/5/2 tablas restauradas con los mismos conteos en PostgreSQL desechable, en 5/5/4 s (muy por debajo del RTO de 4 h). `pruebas/seguridad/respaldo_programado.sh` en verde. **Límite honesto:** `postgres-riesgo` no está arrancado en la pila viva; la copia y restauración de `riesgo` queda por repetir al aplicar ADR 0055. DT-39 se marca hecha con ese alcance declarado.

## Correlación en el borde (WP-05)

`infra/proxy/nginx.conf.tpl`: C-02 genera y propaga `X-Request-ID` en las tres ubicaciones y descarta la cabecera del destino. Verificado con `pruebas/seguridad/correlacion.sh` y con `nginx -t` sobre la plantilla renderizada.

## Sincronización de paros (WP-08)

`POST /api/v1/paros/sincronizar/` acepta lotes de hasta 100 paros con `uuid_cliente`, `captured_at` y `received_at`. Aplica la Matriz §3.3: el servidor prevalece ante un UUID conocido, un cierre doble conserva el primero y deja entrada en Bitácora, y un reloj desfasado más de 5 minutos va a `revision` sin escribir. Un resultado por UUID (`creado|duplicado|revision|error`) permite a la app decidir. La app envía un lote y **no** da por sincronizado lo que el servidor no guardó: corrigió una pérdida silenciosa que el diseño anterior tenía al tratar `aRevision` como éxito.

Verificado con `nucleo/tests/test_sincronizacion_de_paros.py` (**8 passed**), `app/test/funciones/paros` (**15 passed**) y contrato OpenAPI regenerado. Se actualizó `tests/test_roles_y_permisos.py`: el criterio de R-04 pasa de `501` a `200` porque el lote ya existe; el de R-01 sigue siendo `403`. `DT-16` cerrada y RF-13 deja de figurar como fuera del MVP en la Matriz. Durante una corrida con carga del sistema, `test_el_sexto_intento_fallido_es_429_con_retry_after` falló por una pausa de 30 minutos entre intentos que venció la ventana de bloqueo; aislado vuelve a verde (32 pruebas de roles, bloqueo y sincronización).

## Interruptor de los agentes (WP-06)

`AGENTES_HABILITADOS_FILE` se lee en cada petición desde `principal.py`; `/run/secrets/agentes_habilitados` está en `tmpfs`, así que escribir `false` apaga el grafo sin reconstruir ni redesplegar la imagen. `diagnosticos` y `conversaciones` devuelven 503 con estado `deshabilitado` antes de lanzar trabajo o llamar a NIM, y dejan `evento=agente_deshabilitado` en el logger `trazas`. `/v1/salud` sigue 200 e informa el estado. Verificado con 3 pruebas nuevas en `servicios/ms-agentes/tests/integracion/test_api.py` (**206 passed**) y `pruebas/seguridad/interruptor.sh`. Runbook: `docs/operacion/interruptor-agentes.md`. `DT-44` cerrada.

## Clave de NIM (WP-07)

`infra/render/entrypoint.sh` ya no escribe `/tmp/nim_api_key`: entrega la clave a C-04 por un pipe en memoria (`NIM_API_KEY_FILE=/dev/stdin`) y hace `unset NIM_API_KEY` **antes del fork**, de modo que el proceso hijo no la hereda. Sin clave, el archivo es `/dev/null` y el servicio falla cerrado con un mensaje claro. Verificado con `sh -n`, una simulación del pipe y `pruebas/seguridad/p_s13_secretos_nim.sh`. En Podman la clave sigue siendo un secreto montado (ADR 0028). **La rotación en el proveedor y en el dashboard sigue pendiente y es HITL de Seguridad**: `DT-83` permanece abierta por ese único motivo.

## Integración de ramas (WP-01, ADR 0056)

**WP-01a.** `main` pasó de `1cb173f` a `1ac22fe` por `git merge --ff-only area/app`: 51 commits, 0 conflictos. No se reescribió historia. Los gates `estado_del_backlog.sh`, `trazabilidad.sh`, `paridad_ci.sh`, `contratos_congelados.sh` y `correlacion.sh` pasaron sobre `main`.

**WP-01b.** No se fusionó `area/observabilidad` (33 archivos en conflicto). Se portaron cuatro capacidades con test rojo previo y rollback:

| Rebanada | Capacidad portada | Prueba | Rollback |
|---|---|---|---|
| S1 | Acceso JSON en C-02 con `request_id`, `$uri` y `escape=json`, sin `$request_uri` | `pruebas/seguridad/log_json.sh` | quitar `log_format` |
| S2 | `Tmpfs=/run/secrets` en 13 Quadlet y `--tmpfs /run/secrets` en 3 scripts one-shot | `pruebas/seguridad/modo_de_produccion.sh` | revertir el commit de Quadlet |
| S3 | Release exige `key.properties`, nunca debug; `API_URL` HTTPS obligatoria y validada | `flutter test test/arquitectura/compilacion_android_test.dart` | restaurar el fallback de firma y el `defaultValue` |
| S4 | `kid` saneado antes de registrarse y `429` auditado como `limite_de_ritmo` | `pruebas/ejecutar_libs.sh` (42) y test de ms-agentes | restaurar `verificador.py` y regenerar |

Se conservaron las capacidades de `area/app` que el linaje de observabilidad habría retrocedido: reintento por arranque en frío, `TiempoAgotado`, `ErrorDeCertificado`, `patch`, `getTexto` y la correlación `solicitud`. `pruebas/integracion_de_ramas.sh` dejó de medir ancestralidad y verifica las cinco capacidades.

Además se corrigió un defecto funcional detectado al ejecutar las suites: `ms-conocimiento` y `ms-ingesta` no tenían `.containerignore`, así que el `.venv` local con rutas absolutas se copiaba a la imagen y `pytest` no podía arrancar. Con `.containerignore`, **13** y **14** pruebas pasan respectivamente.

## Persistencia del riesgo (WP-03)

`AlmacenPostgres` implementa el puerto `AlmacenDeRiesgo`, usa `pg-riesgo` y sustituye al almacén en memoria en la ruta HTTP. El contrato se ejecuta contra ambos adaptadores: `pruebas/ejecutar_servicio.sh ms-prediccion` → **116 passed** tras WP-04, incluidas supervivencia al recrear el adaptador e idempotencia del registro de predicciones. Infraestructura nueva: red `datos-riesgo`, volumen `pg-riesgo`, contenedor `postgres-riesgo`, secretos `pg_riesgo_*` y `init-riesgo.sh`.

## Disparo del lote (WP-04)

`infra/quadlet/ms-prediccion.timer` dispara cada 15 minutos la unidad one-shot `ms-prediccion-lote.container`, que llama a `POST /v1/lote` con `X-Lote-Clave`. C-03 publica `GET /api/interno/v1/maquinas/` solo para SA-03 con `maquinas:leer:todas`; C-05 obtiene ahí las máquinas y umbrales, ejecuta `EvaluarLote` y persiste cada `ResultadoDeRiesgo` en la tabla `prediccion` de `pg-riesgo`. Verificado con `pruebas/ejecutar_nucleo.sh -q tests/test_maquinas_internas.py` → 4 passed, `pruebas/ejecutar_servicio.sh ms-prediccion -q` → 116 passed y `pruebas/seguridad/temporizador.sh`.
