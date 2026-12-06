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

## Correlación en el borde (WP-05)

`infra/proxy/nginx.conf.tpl`: C-02 genera y propaga `X-Request-ID` en las tres ubicaciones y descarta la cabecera del destino. Verificado con `pruebas/seguridad/correlacion.sh` y con `nginx -t` sobre la plantilla renderizada.

## Persistencia del riesgo (WP-03)

`AlmacenPostgres` implementa el puerto `AlmacenDeRiesgo`, usa `pg-riesgo` y sustituye al almacén en memoria en la ruta HTTP. El contrato se ejecuta contra ambos adaptadores: `pruebas/ejecutar_servicio.sh ms-prediccion` → **116 passed** tras WP-04, incluidas supervivencia al recrear el adaptador e idempotencia del registro de predicciones. Infraestructura nueva: red `datos-riesgo`, volumen `pg-riesgo`, contenedor `postgres-riesgo`, secretos `pg_riesgo_*` y `init-riesgo.sh`.

## Disparo del lote (WP-04)

`infra/quadlet/ms-prediccion.timer` dispara cada 15 minutos la unidad one-shot `ms-prediccion-lote.container`, que llama a `POST /v1/lote` con `X-Lote-Clave`. C-03 publica `GET /api/interno/v1/maquinas/` solo para SA-03 con `maquinas:leer:todas`; C-05 obtiene ahí las máquinas y umbrales, ejecuta `EvaluarLote` y persiste cada `ResultadoDeRiesgo` en la tabla `prediccion` de `pg-riesgo`. Verificado con `pruebas/ejecutar_nucleo.sh -q tests/test_maquinas_internas.py` → 4 passed, `pruebas/ejecutar_servicio.sh ms-prediccion -q` → 116 passed y `pruebas/seguridad/temporizador.sh`.
