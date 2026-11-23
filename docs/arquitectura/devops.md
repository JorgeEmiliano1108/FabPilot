# DevOps: construcción, despliegue, operación y CI

Decisiones: ADR 0004 (Nginx), 0005 (Quadlet), 0007 (uv). Todo corre en Podman rootless. Este documento describe lo que existe en `infra/` y `pruebas/` y marca lo que falta.

## 1. Mapa de scripts

| Tarea | Comando | Qué hace |
|---|---|---|
| Construir imágenes | `infra/scripts/construir.sh proxy nucleo ms-telemetria ms-prediccion ms-agentes simulador` | `podman build` → `localhost/fabpilot-<componente>:dev` |
| Crear secretos | `infra/scripts/secretos.sh` | Podman secrets aleatorios (BD, Django, claves SA-01…SA-03) y certificado TLS autofirmado de desarrollo; idempotente |
| Instalar Quadlet | `infra/scripts/instalar.sh` | Enlaza `infra/quadlet/*` a `~/.config/containers/systemd/` y recarga systemd de usuario |
| Migrar C-07 / C-08 | `infra/scripts/migrar-nucleo.sh`, `migrar-telemetria.sh` | Contenedor de un solo uso con usuario de migraciones (no corre en producción) |
| Dar de alta dispositivo | `infra/scripts/alta-simulador.sh sim-01 <pyme_id> <maquina_id>` (usa `registrar-dispositivo.sh`) | Registra el dispositivo en C-08 (solo su hash) y guarda el token como Podman secret; el simulador se arranca con `systemctl --user start simulador` |
| Exportar contrato C-03 | `infra/scripts/contrato.sh` | `manage.py spectacular` → `docs/contratos/nucleo.openapi.yaml` |
| Exportar contratos C-04…C-06 | `infra/scripts/contratos-servicios.sh` | `app.openapi()` sin red ni secretos → `docs/contratos/ms-<servicio>.openapi.json` |
| Pruebas C-03 | `pruebas/ejecutar_nucleo.sh [args pytest]` | PostgreSQL desechable + imagen `--target pruebas` |
| Pruebas de un servicio | `pruebas/ejecutar_servicio.sh <ms-telemetria\|ms-prediccion\|ms-agentes\|simulador>` | Igual; levanta PostgreSQL solo para ms-telemetría |
| Pruebas de las librerías | `pruebas/ejecutar_libs.sh [args pytest]` | Imagen de pruebas de cada proyecto de `libs/` (S2/S3) |
| Código compartido de los servicios | `infra/scripts/generar-seguridad.py [--comprobar]` | Genera 19 archivos: seguridad (`seguridad.py`, `config.py`, `token_servicio.py`, `base_de_datos.py`, `tests/claves.py`) desde `libs/seguridad_servicio/`, y observabilidad (`observabilidad.py` y el middleware ASGI) desde `libs/observabilidad/` al núcleo y a los servicios; `--comprobar` falla si una copia se editó, falta o sobra (S2/S3, ADR 0023 y ADR 0024) |
| P-S09 puertos | `pruebas/seguridad/p_s09_puertos.sh` | `nmap` sobre la IP de la interfaz; solo debe responder el puerto del proxy |
| P-S12 contenedores | `pruebas/seguridad/p_s12_contenedores.sh` | `podman inspect`: usuario ≠ 0, raíz de solo lectura, sin capacidades |
| Aislamiento de BD | `pruebas/seguridad/aislamiento_bd.sh` | Privilegios mínimos por rol de BD |
| Montaje de claves de servicio | `pruebas/seguridad/montajes_de_claves.sh` (también en `ci-local.sh`) | Lee los Quadlet: cada contenedor monta solo sus claves Ed25519 (ADR 0006 v2); no necesita Podman |
| Claves de servicio | `pruebas/seguridad/claves_de_servicio.sh` | Los pares `jwt_saXX_*` existen, son Ed25519 y coherentes; ninguna privada en el repositorio |
| Falsificación de tokens | `pruebas/seguridad/falsificacion_jwt.sh` | Con las claves reales, en una red desechable: un token firmado con la privada de X para la cuenta Y da 401 en C-04, C-05 y C-06 |
| Imágenes sin gestor de paquetes | `pruebas/seguridad/sin_pip.sh` (en `ci-local.sh --seguridad`) | Construye las cinco imágenes finales de Python con etiqueta `:sinpip`: sin `pip`, sin `ensurepip` y con la aplicación importando |
| Roles y migraciones | `pruebas/seguridad/roles_y_migraciones.sh` (en `ci-local.sh --seguridad`) | PostgreSQL desechable con el script de roles de producción: migra como `migraciones_nucleo` y ejercita acceso, bloqueo, rotación y cierre de sesión como `svc_django`; comprueba que no puede borrar |
| Lint | `pruebas/lint.sh` (en `ci-local.sh` y en `ci.yml`) | `ruff` 0.17.2 con las reglas F y E9 sobre todo el Python: imports sin usar, nombres sin definir y errores de sintaxis; necesita `uv` |
| Cabeceras del proxy | `pruebas/seguridad/cabeceras_del_proxy.sh` (en `ci-local.sh --seguridad` y en `ci.yml`) | Levanta el proxy real con un certificado temporal: 7 cabeceras en 200 y 404, `/api/interno/` en 404 con rutas disfrazadas, sin cabeceras duplicadas con un destino que trae las suyas, y 429 al superar el límite |
| Matriz de acceso | `pruebas/permisos/generar_matriz_de_acceso.py --comprobar` (en `ci-local.sh` y en `ci.yml`) | Regenera en memoria `nucleo/tests/matriz_de_acceso.py` desde la Matriz §6.1 y falla si el archivo versionado es distinto; el núcleo prueba con él cada ruta por rol |
| Base de las imágenes Python | `pruebas/seguridad/base_de_imagenes.sh` (en `ci-local.sh --seguridad` y en `ci.yml`) | Una sola base fijada por digest en los cinco `Containerfile` y versiones mínimas de `apt` y `zlib1g` en las imágenes construidas |
| Dependencias de Python | `pruebas/seguridad/auditoria_dependencias.sh` (en `ci-local.sh --seguridad` y en `ci.yml`) | `uv export` de cada `uv.lock` y `pip-audit` 2.10.1; falla ante cualquier vulnerabilidad conocida; necesita red y `uv` |
| Dependencias de la app | `pruebas/seguridad/auditoria_dart.sh` (en `ci-local.sh --seguridad`, `ci.yml` y `seguridad-programada.yml`) | Trivy 0.76.1 sobre `app/pubspec.lock` (crítico y alto con corrección); no necesita Flutter; necesita red |
| Paridad del CI | `pruebas/seguridad/paridad_ci.sh` (también en `ci-local.sh` y en `ci.yml`) | Lee `ci.yml` y `ci-local.sh`: todo script que el segundo ejecuta lo ejecuta el primero; checkouts sin credenciales persistentes; Trivy acumula el código de salida; sin restos de las claves HMAC |
| Acciones por SHA | `pruebas/seguridad/acciones_por_sha.sh` (también en `ci-local.sh` y en `ci.yml`) | Lee los flujos de `.github/workflows/`: cada `uses:` externo va fijado por SHA de 40 caracteres con su etiqueta `# vX.Y.Z`; las acciones locales se permiten; `docker://` por etiqueta se rechaza (DT-09) |
| Modo de producción | `pruebas/seguridad/modo_de_produccion.sh` (también en `ci-local.sh`) | Lee los Quadlet: ninguno activa `MODO=desarrollo` ni `PERSISTENCIA`/`ADAPTADORES` con `memoria`; no necesita Podman |
| App Flutter | `cd app && flutter test` | Pruebas de widget, migraciones de Drift y sincronización |

## 2. Entornos y redes

| Red Podman | Contiene |
|---|---|
| `borde` | proxy, simulador |
| `app` | proxy, django, ms-telemetría, ms-predicción, ms-agentes |
| `datos-nucleo` | django, postgres-núcleo |
| `datos-telemetria` | ms-telemetría, postgres-telemetría |
| `salida` | solo ms-agentes (internet hacia E-01 y E-02, ADR 0009) |

Cada `.container` en `infra/quadlet/` declara `User` (10001; 70 en PostgreSQL y 101 en el proxy), `ReadOnly=true`, `DropCapability=ALL`, `NoNewPrivileges=true`, `Tmpfs=/tmp`, `HealthCmd` (salvo el simulador, que es de un solo uso) y los secretos que monta (RNF-05, RNF-09). Las unidades que montan secretos declaran además `Tmpfs=/run/secrets`: con la raíz de solo lectura, Podman 6.2 y crun 1.31 no crean el punto de montaje y el contenedor falla con `start-limit-hit` (incidente del 2026-11-19). El proxy escucha en 8443 sin root; publicar 443 exige `net.ipv4.ip_unprivileged_port_start` (ADR 0004). **Hoy solo existe el entorno de desarrollo** (imágenes `:dev`, certificado autofirmado).

## 3. Secuencia de arranque desde cero

1. `infra/scripts/construir.sh …` (todas las imágenes).
2. `infra/scripts/secretos.sh`.
3. `infra/scripts/instalar.sh` y `systemctl --user start postgres-nucleo postgres-telemetria`.
4. `infra/scripts/migrar-nucleo.sh` y `migrar-telemetria.sh`.
5. `systemctl --user start django ms-telemetria ms-prediccion ms-agentes proxy`.
6. `infra/scripts/alta-simulador.sh sim-01 <pyme_id> <maquina_id>` y `systemctl --user start simulador` (requiere una PYME y una máquina ya creadas en C-07).
7. Verificar: `curl -k https://localhost:8443/salud` y `pruebas/seguridad/p_s09_puertos.sh`.

Los pasos 3 a 7 se redactaron a partir de los scripts y archivos Quadlet; **no se ejecutaron al escribir este documento**. Confirmar nombres de unidad con `systemctl --user list-units 'fabpilot*' '*.service'` y ajustar.

## 4. Operación

| Tema | Estado | Pendiente |
|---|---|---|
| Salud | `/api/v1/salud` (Django), `/v1/salud` (FastAPI), `/salud` (proxy); `HealthCmd` en Quadlet | Alertar si el estado no es `healthy` |
| Logs | Un envelope JSON único con `ts`, `nivel`, `logger`, `request_id`, `evento` y campos (ADR 0024): seguridad, acceso y trazas de agentes (`TrazadorEnLog`). El acceso lo escribe la aplicación una vez por petición (sin query, cuerpo, correo, token ni IP); gunicorn y uvicorn no emiten access logs. Los eventos de seguridad conservan IP y usuario actuales | Agregación centralizada |
| Correlación | Implementada: el proxy genera `X-Request-ID` (autoritativo, `always`), lo valida cada servicio, lo devuelve al cliente, lo propaga a las llamadas internas y lo escribe en todas sus líneas. Un cliente no puede imponerlo (ADR 0024, DT-07) | Unir con trazas OTel (`traceparent`) cuando exista recolección |
| Respaldo y restauración | Volúmenes `pg-nucleo`, `pg-telemetria` | `pg_dump` programado y prueba de restauración |
| Rotación de secretos | Se crean una vez | Procedimiento de rotación (`podman secret rm` + recrear + reinicio) |
| Actualización | `construir.sh` + `systemctl --user restart` | Versionado de imágenes por digest, no `:dev` |
| Incidentes | — | Runbook mínimo: cuenta de servicio comprometida, fuga de token de dispositivo, proveedor LLM caído (se devuelve `incompleto`) |

### 4.1 Actualización de la pila viva

Toda actualización que cambie código o esquema sigue este orden. Sin confirmación escrita del responsable, ventana acordada y etiqueta de retroceso, no se aplica.

1. **Congelar.** Registrar `git rev-parse HEAD`, `git status` limpio y los digests de las imágenes vivas: `podman image inspect --format '{{.Digest}}' localhost/fabpilot-<componente>:dev`.
2. **Respaldar.** Ejecutar `infra/scripts/respaldar.sh` y guardar ruta, tamaño y conteos de tablas.
3. **Etiquetar el retroceso.** Para cada imagen que se va a reemplazar: `podman tag localhost/fabpilot-<componente>:dev localhost/fabpilot-<componente>:<etiqueta>`. La etiqueta nombra la rebanada que se despliega (por ejemplo `:previo-s3`).
4. **Construir.** `infra/scripts/construir.sh <componentes>`.
5. **Migrar antes de reiniciar.** `infra/scripts/migrar-nucleo.sh` y, si toca, `migrar-telemetria.sh`. Las migraciones se escriben hacia adelante y compatibles: el código anterior debe tolerar el esquema nuevo mientras dura el reinicio.
6. **Instalar Quadlet y reiniciar.** `infra/scripts/instalar.sh` y `systemctl --user restart <unidades>`.
7. **Aceptar.** Salud de cada servicio, pruebas de la rebanada, `p_s09_puertos.sh`, cabeceras del proxy y correlación de `X-Request-ID` si el cambio la toca.
8. **Retroceder si falla.** Volver a etiquetar `:<etiqueta>` como `:dev` y reiniciar. Las migraciones no se revierten automáticamente; si el esquema nuevo no es compatible con el código anterior, el retroceso es un arreglo hacia adelante.

El registro de lo aplicado (fecha, ventana, HEAD, digests, resultado) va en el plan de la rebanada o en `docs/calidad/`.


## 5. Pipeline de CI propuesto

**Reproducción local.** `pruebas/ci-local.sh` ejecuta con Podman las etapas del CI que se pueden correr sin GitHub: `nucleo`, `arquitectura`, `servicios` y `contratos` (por defecto), `app` si Flutter está instalado y, con `--seguridad`, Semgrep, gitleaks, Trivy con las versiones de `ci.yml` sobre las seis imágenes y sobre `app/pubspec.lock`, y `pip-audit` de los `uv.lock` (descargan imágenes y reglas de la red; Semgrep con `--config auto` envía métricas, igual que el CI). `--solo etapa[,etapa]` ejecuta solo las indicadas. Termina en 0 únicamente si **todas las etapas ejecutadas** pasan; las omitidas se listan aparte y no cuentan como paso. Comprobado el 2026-11-04: pasa sobre `main` (núcleo 40 passed y 9 xfailed; servicios 75, 51, 105 con 15 xfailed y simulador 5; contratos sin diferencias) y falla (`BROKEN`, código 1) con un `import fastapi` plantado en un dominio. Usa `--security-opt label=disable` en los montajes para no reetiquetar el repo con SELinux.

El flujo está definido en `.github/workflows/ci.yml` (GitHub Actions) con estas etapas. **Todavía no se ejecutó en un runner**; los comandos de Semgrep, gitleaks y Trivy y las versiones fijadas deben validarse en la primera corrida. El job `python` ejecuta la suite completa del núcleo: `tests/test_alertas_internas.py` corre sin marcas `xfail` desde que se cerró DT-16 (la app `alertas` existe). El código compartido de seguridad y de observabilidad de los servicios no se edita en cada uno: se genera desde `libs/` y `--comprobar` falla si una copia difiere (S2/S3, ADR 0023 y ADR 0024). Las acciones de GitHub van fijadas por **SHA completo** con su etiqueta al lado (por ejemplo `actions/checkout@3d3c42e5… # v7.0.1`), y `pruebas/seguridad/acciones_por_sha.sh` falla si alguna vuelve a quedar por etiqueta o rama (DT-09). Cada trabajo tiene `timeout-minutes`. El escaneo por calendario vive aparte, en `.github/workflows/seguridad-programada.yml`: lunes 06:17 UTC y bajo demanda, repite Semgrep, gitleaks, `pip-audit`, Trivy sobre `app/` y Trivy sobre las seis imágenes (DT-40, DT-41); también corre en local con `pruebas/ci-local.sh --seguridad`. Etapas mínimas, que corresponden a pruebas de la Matriz:

| Etapa | Herramienta | Prueba / requisito | Falla si… |
|---|---|---|---|
| Unitarias e integración Python | `pruebas/ejecutar_nucleo.sh`, `ejecutar_servicio.sh` ×4 | P-U*, P-I*, P-A*, P-S02…S08 | alguna falla |
| Arquitectura | `pruebas/ejecutar_arquitectura.sh`: `import-linter` y prueba negativa P-U06 por servicio | P-U06, RNF-02, CQ-09, TL-4 | el dominio importa algo prohibido o un puerto importa un tipo de la tecnología |
| App | `flutter analyze`, `flutter test` | P-U08, RF-13 | falla o hay avisos |
| Análisis estático | Semgrep | P-S11, RNF-04 | hallazgo crítico o alto |
| Dependencias | `pip-audit`, auditoría de Dart | P-S11, A03:2025 | vulnerabilidad crítica o alta |
| Imágenes | Trivy sobre cada imagen | P-S11, A08:2025 | hallazgo crítico o alto |
| Secretos | gitleaks | P-S13, RNF-09 | cualquier secreto |
| Contenedores y red | `p_s12_contenedores.sh`, `p_s09_puertos.sh` | P-S12, P-S09 | desviación |
| Dinámico | OWASP ZAP contra el proxy | P-S11 | hallazgo crítico o alto |
| Carga | Locust | P-I04, RNF-08 | p95 > 500 ms `[meta propuesta]` |
| Contratos | `contrato.sh`, `contratos-servicios.sh` y `git diff --exit-code docs/contratos` | README §6 | contrato cambiado sin actualizar |

**Nota de alcance (DT-81):** `p_s09_puertos.sh` y `p_s12_contenedores.sh` son comprobaciones **de pila viva** (exigen contenedores en marcha, `nmap`, `ss`); no son etapas de `ci.yml` ni de `ci-local.sh`. Lo mismo aplica a `aislamiento_bd.sh`, `claves_de_servicio.sh`, `falsificacion_jwt.sh` y a los escaneos dinámicos (ZAP, Locust), pendientes de ejecución con el despliegue real. La lista completa está en `docs/operacion/decisiones-pendientes.md`.

Regla de liberación del Plan (Matriz §4.3, D-12): v0.1.0 si CQ-06, CQ-07, CQ-08 (parcial y sin escaneo dinámico si se acepta D-21) y CQ-09 cumplen su umbral; CQ-01 pasa a v0.2.

## 6. Cadena de suministro

Lockfiles `uv.lock` y `pubspec.lock` (ADR 0007), imagen de PostgreSQL fijada por digest (ver `pruebas/ejecutar_nucleo.sh`), modelo LLM por nombre y versión (se fija al cerrar D-05). SBOM por imagen generado por `infra/scripts/sbom.sh` y publicado en CI (DT-09); falta firmar o verificar digests de las imágenes propias, y definir rollback (volver al digest anterior con `systemctl --user restart`; las migraciones de BD no se revierten automáticamente: escribirlas hacia adelante y compatibles).
