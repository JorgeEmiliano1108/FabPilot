# Plan de entrega v0.1.0 (alcance reducido)

Actualizado el 2026-11-07 con las decisiones D-12, D-13 y D-14 del responsable, con la capacidad recalculada desde esa fecha y con las tareas PL-18 a PL-20 que surgieron del escaneo de seguridad de PL-03 (`seguridad/escaneo-2026-11-07.md`). D-20 y D-21 son propuestas pendientes de decisión.

## 1. Resumen
v0.1.0 (alcance reducido, D-12) entrega un **backend demostrable y seguro**: firma Ed25519 por cuenta entre servicios (D-13), autenticación endurecida, borradores y aprobaciones con permisos, transacción, concurrencia y bitácora, y los escaneos de seguridad ejecutados y corregidos. Se demuestran **CQ-06, CQ-07, CQ-08 (parcial, sin escaneo dinámico: D-21) y CQ-09**; CQ-01 pasa a v0.2.
La app queda fuera (D-14), igual que la funcionalidad nueva A a D (solo diseño y ADR por aprobar), las alertas, el diagnóstico con modelo de lenguaje, el tablero y las notificaciones. `check --deploy` y el simulador sin `--inseguro-dev` (PL-11 y PL-16) pasan a v0.1.1.
**Riesgo principal:** 43 h planificadas frente a 38,4 planificables (reserva efectiva 5,0 h, 10,4 %; D-20 propuesta). Si al cierre del lunes 09 el retraso pasa de 2 h, PL-13 y PL-14b pasan a v0.1.1 y CQ-07 sale de v0.1.0. PL-04 necesita además añadir `cryptography` y tener red; si falla, D-13 se vuelve a decidir.

## 2. Estado actual
Pruebas: última ejecución real del cuerpo de esta tabla el 2026-11-04 (`pruebas/ci-local.sh`). Las filas RF-01, RF-02, RNF-03, RNF-09 y CQ-06 se revisaron el 2026-11-08 con lo hecho en PL-05 a PL-10 y PL-18.

| Requisito / CQ | Estado | Evidencia |
|---|---|---|
| RF-01 | Parcial | `nucleo/config/settings.py:104-105` (15 min / 8 h), `nucleo/tests/test_autenticacion.py`; **desde el 2026-11-08:** bloqueo tras 5 intentos, límite de ritmo, rotación de refresh, lista negra y cierre de sesión (PL-08, PL-09). Faltan los validadores de contraseña (DT-04) |
| RF-02 | Parcial | `PymeManager` y `nucleo/tests/test_aislamiento_pyme.py` (P-S02) en máquinas y paros; A-1 (DT-45) corregido en el repositorio con Ed25519 y montaje mínimo (PL-04 a PL-07); falta aplicarlo a la pila en marcha. El emisor sigue fijando `pyme` (ADR 0006) |
| RF-03 | Parcial | `activos/models.py` (umbral 0–1); `MaquinaVista` solo lista y detalle; sin componentes ni repuestos (DT-18) |
| RF-04 | Cumple | ms-telemetria 75 passed (2026-11-04): 422 con registro, 403 con token ajeno (`tests/integracion/test_api.py`) |
| RF-05 | Parcial | `paros/models.py:30` restricción `fin > inicio`; P-U03 sin prueba |
| RF-06 | No cumple | Modelo placeholder 0.0 (`modelo_y_almacen.py`); alertas internas 501 (`internos/vistas.py`); nada dispara el cálculo (DT-23) |
| RF-07 | Parcial | Grafo y citas probados con modelo de memoria (`test_grafo.py`, `tests/contrato/`); desplegado = `ModeloNoConfigurado` (D-05) |
| RF-08 | No cumple | T-04/T-05 `NotImplementedError` (`ms-agentes/.../clientes_http.py`) |
| RF-09 | Parcial | **Desde el 2026-11-10:** modelos `Borrador` y `Aprobacion` y endpoints para aprobar y rechazar, solo R-02 y R-03, con transacción y 409 (S3, S4). Falta crearlos (T-05, v0.2) y editarlos (D-27) |
| RF-10 | No cumple | Sin app de tablero (la app vacía se retiró el 2026-11-14; se crea con PL-63) |
| RF-11 | Parcial | Solo inserción a nivel de base (P-S08, `0003_solo_insercion.py`); **desde el 2026-11-10** cada decisión de un borrador escribe su entrada con `referencia`. No escriben las acciones de los agentes (A-5, DT-49) |
| RF-12 | No cumple | Sin app de notificaciones (la app vacía se retiró el 2026-11-14; se crea con PL-65) |
| RF-13 | No cumple | Servidor 501 (`paros/vistas.py`); lógica de la app sin cablear y sin ejecutar |
| RNF-01 | Parcial | El proxy publica 8443, no 443 (`proxy.container:9`); `/api/interno` bloqueado en `nginx.conf.tpl` sin prueba |
| RNF-02 | Cumple | import-linter 4/4 contratos en los 3 servicios y P-U06 (2026-11-04) |
| RNF-03 | Parcial | `test_ninguna_vista_queda_con_el_permiso_por_defecto`; 2 de 11 acciones de §6.1 con prueba (DT-36); el mínimo privilegio entre servicios se corrigió en el repositorio (A-1, DT-45) |
| RNF-04 | No cumple | Escaneo del 2026-11-07 (`seguridad/escaneo-2026-11-07.md`): Semgrep 4 y Trivy 52 hallazgos altos o críticos abiertos; ZAP sin ejecutar |
| RNF-05 | Parcial | Quadlet declara `User`, `ReadOnly` y `DropCapability` (ADR 0005); P-S12 sin ejecución registrada |
| RNF-06 | Parcial | Enmascarado probado (`test_privacidad.py`, `test_grafo.py`); envío a LangSmith sin verificar (D-05) |
| RNF-07 | Cumple (dominio) | `test_limites_y_herramientas.py`, `test_grafo.py`: 10 pasos, 60 s, tokens |
| RNF-08 | No verificable | P-I04 no existe |
| RNF-09 | Parcial | Secretos como Podman secrets (`secretos.sh`); gitleaks sin hallazgos el 2026-11-07; `claves_de_servicio.sh` busca claves privadas versionadas; claves privadas JWT con `mode=0400` (los demás secretos aún no, DT-66) |
| CQ-01 | No cumple | Historias Must de RF-06…RF-10 y RF-12 sin implementar; se traslada a v0.2 por D-12 (2026-11-07) |
| CQ-02 | No cumple | Sin tablero ni P-U05 |
| CQ-03 | No cumple | Modelo placeholder |
| CQ-04 | No verificable | Sin P-E01 ni prueba con usuarios |
| CQ-05 | Parcial | Estados completo, incompleto y sin evidencia probados con modelo de memoria |
| CQ-06 | Parcial | **2026-11-14:** probado en máquinas, paros y borradores y sobre la pila viva (`aislamiento_bd.sh`); alertas y tablero no existen (v0.2) |
| CQ-07 | Cumple (lo que existe) | **2026-11-14:** P-S07, P-S10 (11 rutas) y `falsificacion_jwt.sh` en la pila viva; P-S06 parcial (límite de monto en v0.2) |
| CQ-08 | Parcial | **2026-11-14:** Semgrep 0 de error, gitleaks limpio, Trivy 0 altos o críticos en 6 imágenes, pip-audit 0; sin ZAP (D-21). Ver `seguridad/escaneo-2026-11-14.md` |
| CQ-09 | Cumple | 2026-11-14: import-linter y P-U06 en verde en los 3 servicios |
| CQ-10 | No verificable | Instalación no medida |

## 3. Capacidad
Recalculada el 2026-11-07, porque el 2026-11-06 pasó sin trabajo registrado en el repositorio.

| Concepto | Horas |
|---|---|
| Días disponibles: 2026-11-07 a 2026-11-12 (6 días × 8 h × 1 persona) | 48 |
| Reserva del 20 % para imprevistos y verificación | 9,6 |
| Horas planificables | 38,4 |
| Horas planificadas (sección 4) | 43 |
| Exceso sobre lo planificable | 4,6 |
| Reserva efectiva tras el exceso | 5,0 (10,4 % de 48 h) |

El exceso de 4,6 h se compone de 0,6 h que ya había (con PL-11 y PL-16 movidas a v0.1.1) y 4,0 h de tareas nuevas del escaneo de PL-03: PL-18 (1 h), PL-19 (2 h) y PL-20 (1 h). Sale de la reserva (ver D-20, propuesta). Ninguna tarea Must se recortó en silencio.

**Corte pactado (parte de D-20).** Si al cierre del lunes 09 el retraso acumulado supera 2 h, PL-13 y PL-14b (aprobaciones, CQ-07) pasan a v0.1.1 y CQ-07 sale de v0.1.0. No se recorta ninguna tarea de seguridad: la funcionalidad cede antes que la seguridad. Alternativa: entrega el 2026-11-13, que devuelve 8 h.

## 4. Plan por día
| Día | Tarea | ID cubierto | Horas | Criterio de terminado | Depende de |
|---|---|---|---|---|---|
| sáb 07 | PL-01 Registrar las decisiones D-12, D-13 y D-14 (tomadas el 2026-11-07) en la Matriz §7 y en este plan; el ADR 0016 queda pendiente (límite 2026-11-10) | DT-12 | 1 | `grep -cE "^\| D-1[234] " docs/MATRIZ_TRAZABILIDAD.md` = 3; ADR 0016 con decisión antes del 2026-11-10 (hecho el 2026-11-07) | — |
| sáb 07 | PL-03 Ejecutar `pruebas/ci-local.sh --seguridad` y clasificar cada hallazgo crítico o alto (incertidumbre técnica más alta, va primero) | CQ-08, RNF-04, P-S11, P-S13 | 3 | Salida registrada; cada crítico o alto con tarea o descarte motivado (hecho el 2026-11-07: `seguridad/escaneo-2026-11-07.md`) | — |
| sáb 07 | PL-04 ADR 0006 v2 (firma Ed25519 por cuenta) y `pyjwt[crypto]` con versión estable consultada en los 4 paquetes | A-1 (DT-45), RF-02, RNF-03 | 3 | `grep -c '^name = "cryptography"' nucleo/uv.lock servicios/*/uv.lock` = 1 en cada uno; `ci-local.sh` en 0 (hecho el 2026-11-07: ver el ADR 0006 v2) | PL-01 |
| sáb 07 |PL-19a Proxy: `apk upgrade --no-cache` en `infra/proxy/Containerfile` (corrige el crítico de `brotli-libs` y los altos de `curl` y `libexpat`)| CQ-08, RNF-04, P-S11 | 0,5 | Trivy sobre `fabpilot-proxy:dev`: 0 críticos y 0 altos; `pruebas/seguridad/p_s12_contenedores.sh` en verde (hecho el 2026-11-07: 7 → 0; ver el seguimiento en `seguridad/escaneo-2026-11-07.md`) | PL-03 |
| sáb 07 |PL-19s Consultar si existe un digest de `python:3.14-slim` con `apt` 3.0.4 o superior y `zlib1g` corregido (Trivy sobre la imagen base); anotar versión y fecha| CQ-08 | 0,5 | Respuesta (sí o no) anotada en `seguridad/escaneo-2026-11-07.md` (hecho el 2026-11-07: sí, en parte; corrige `apt` pero no `zlib1g`) | PL-03 |
| dom 08 | PL-05 `infra/scripts/secretos.sh` genera par de claves por SA-01…SA-03 como Podman secrets | A-1 | 2 | `podman secret ls` lista privada y pública por cuenta; P-S13 sin hallazgos (hecho el 2026-11-07: `pruebas/seguridad/claves_de_servicio.sh` en verde; gitleaks con 1 falso positivo suprimido por huella exacta en `.gitleaksignore`, ver `seguridad/escaneo-2026-11-07.md`) | PL-04 |
| dom 08 | PL-06 Emisores (C-04, C-05) firman con su privada; verificadores (C-04, C-05, C-06 y `internos` de C-03) aceptan solo `EdDSA` con la pública de `sub` | A-1, P-S01 | 4 | Suites de los 4 paquetes en verde con `algorithms=["EdDSA"]`; Semgrep: 0 hallazgos de `unverified-jwt-decode` (la lectura de `sub` pasa a `kid` en la cabecera) (hecho el 2026-11-08: núcleo 48 passed y 9 xfailed; ms-telemetria 90; ms-prediccion 69; ms-agentes 123 y 15 xfailed; Semgrep 0 hallazgos ERROR, antes 4; ver ADR 0006) | PL-05 |
| dom 08 | PL-02 Registrar los 9 hallazgos Alta de la auditoría como DT-45…DT-53; bajar estados falsos (`owasp.md` A07/A09/A10, `calidad` trazabilidad, `frontend.md` MASVS, DT-01, DT-20, R-9) | DT-45…DT-53 | 2 | `grep -c "implementados y probados" docs/seguridad/owasp.md` = 0; `grep -cE "^\| DT-(4[5-9]\|5[0-3])" docs/deuda-tecnica.md` = 9 (hecho el 2026-11-08, ampliado a DT-45…DT-74 por la auditoría del 2026-11-08; ver `deuda-tecnica.md`) | — |
| lun 09 | PL-07 Cada contenedor monta solo su privada y las públicas de quien lo llama; prueba de falsificación | A-1, P-S01, RNF-03 | 3 | Prueba nueva: token firmado con la privada de X para `sub` SA-Y → 401 (roja con HS256, verde tras el cambio); `grep Secret= infra/quadlet/*.container` sin privadas ajenas (hecho el 2026-11-08 en el repositorio: `montajes_de_claves.sh` y `falsificacion_jwt.sh`, ver ADR 0006; **falta aplicarlo a la pila en marcha**: reiniciar las unidades, decisión del responsable) | PL-06 |
| lun 09 | PL-08 Bloqueo tras 5 intentos fallidos y throttling DRF | DT-04, RF-01, P-U01 | 4 | P-U01: 6.º intento → 429 o bloqueo de 15 min; núcleo en verde (hecho el 2026-11-08: núcleo 62 passed y 9 xfailed, 14 pruebas nuevas; Semgrep 0 hallazgos ERROR; falta aplicar la migración 0002 a la pila en marcha, ver ADR 0008) | — |
| lun 09 |PL-18 Quitar `pip` de la etapa final de `nucleo`, `ms-telemetria`, `ms-prediccion`, `ms-agentes` y `simulador`| CQ-08, RNF-04 | 1 | Trivy sobre las 5 imágenes: sin `msgpack`, `setuptools` ni `urllib3`; `pruebas/ci-local.sh --solo servicios` en verde (hecho el 2026-11-08: las cinco imágenes pasan de 9 a 4 hallazgos altos o críticos y ya no informan `msgpack`, `setuptools` ni `urllib3`; quedan los 4 de PL-19b; ver `seguridad/escaneo-2026-11-07.md`) | PL-03 |
| mar 10 | PL-09 Rotación de refresh y lista negra | DT-04, RF-01 | 2 | Refresh reutilizado → 401; núcleo en verde (hecho el 2026-11-08: núcleo 76 passed y 9 xfailed, 14 pruebas nuevas; verificado además con los roles reales de la base; añade `POST /api/v1/auth/logout/`; ver ADR 0008) | PL-08 |
| mar 10 | PL-10 Los adaptadores de memoria no arrancan sin bandera de desarrollo | DT-29 | 2 | Prueba por servicio: `memoria` sin la bandera → error que la nombra; 3 suites en verde (hecho el 2026-11-08: ms-telemetria 98 con PostgreSQL, ms-prediccion 77, ms-agentes 131 y 15 xfailed; los tres contenedores salen con código 1 y el error sin la bandera; ver `arquitectura/c4.md`) | — |
| mar 10 | PL-14a Matriz de denegación generada desde la Matriz §6.1 para los endpoints existentes, con control de rutas no cubiertas | DT-36, P-S10, RNF-03 | 2 | Una ruta nueva sin entrada hace fallar la suite (comprobado con una ruta de prueba); núcleo en verde (hecho el 2026-11-08: 27 pruebas nuevas, núcleo 103 passed y 9 xfailed; la ruta nueva sin clasificar y tres cambios de roles hacen fallar la suite; ver `deuda-tecnica.md` DT-36). **Semgrep no se pudo ejecutar sobre estos archivos:** `semgrep.dev` no respondía | — |
| mar 10 |PL-19b Fijar el digest `sha256:af8a5aa1…` (índice de `python:3.14-slim` del 2026-11-05, con `apt` 3.0.4) en los 5 `Containerfile` Python y añadir `apt-get install --only-upgrade zlib1g` en la etapa final (Debian-Security ofrece la versión `+deb13u1`)| CQ-08, RNF-04 | 1 | Trivy sobre las 5 imágenes: 0 críticos y 0 altos; `ci-local.sh --solo servicios` en verde (hecho el 2026-11-08: 4 → 0 altos o críticos en las 5 imágenes y `ci-local.sh --seguridad --solo trivy` en verde sobre las 6; ver `seguridad/escaneo-2026-11-07.md`) | PL-19s, PL-18 |
| mié 11 | PL-12 Modelos `Borrador` y `Aprobacion` con filtro por PYME, metadatos del ADR 0016 y restricción de una aprobación por borrador | DT-18, RF-09 | 4 | Migración aplica y revierte; P-S02 sobre `Borrador`; escritura sin ORM que viola la restricción → `IntegrityError` | PL-01, PL-14a |
| mié 11 | PL-13 Aprobar y rechazar solo R-02/R-03, en una transacción, con `select_for_update` y entrada de bitácora | RF-09, RF-11, DT-37, DT-38, A-5 (DT-49) | 4 | P-S07: R-04 y SA-02 → 403; dos aprobaciones concurrentes → una 200 y otra 409; falla inyectada → nada escrito; entrada de bitácora por decisión | PL-12 |
| jue 12 | PL-14b Añadir borrador y aprobación a la matriz de denegación y etiquetar P-S06 | DT-36, P-S06, CQ-07 | 1 | Matriz cubre las rutas nuevas; P-S06 etiquetada | PL-13 |
| jue 12 |PL-20 `uvx pip-audit` sobre los lockfiles de los 5 paquetes Python| CQ-08, RNF-04, DT-41 | 1 | Salida registrada en `docs/seguridad/`; 0 hallazgos críticos o altos, o cada uno con tarea o descarte motivado (hecho el 2026-11-08: 0 vulnerabilidades en los 4 `uv.lock`, que son los que hay: el simulador no tiene dependencias; ver `seguridad/escaneo-2026-11-07.md`) | — |
| jue 12 | PL-17 Verificación de entrega: `ci-local.sh` y `--seguridad`, filas de CQ-06/07/08/09 en `calidad/iso25012-25040.md` §3 | CQ-06…CQ-09 | 2 | `ci-local.sh` en 0; una fila por CQ con fecha, versión y valor | Todas |

Horas por día: sáb 07 = 8; dom 08 = 8; lun 09 = 8; mar 10 = 7; mié 11 = 8; jue 12 = 4. Total: 43 h. PL-11 y PL-16 pasan a v0.1.1 (sección 6). PL-18, PL-19a, PL-19s, PL-19b y PL-20 son tareas nuevas del escaneo de PL-03; PL-19 suma 2 h (0,5 + 0,5 + 1).

### 4.1 Ampliación del 2026-11-08 (auditoría de arquitectura y DevSecOps)

La auditoría del 2026-11-08 (documentación frente a código, seguridad y preparación para la liberación) añadió tareas y amplió PL-02. Las deudas que originan las tareas están en `deuda-tecnica.md` (DT-45 a DT-74).

| Tarea | Horas | Estado | Criterio de terminado |
|---|---|---|---|
| PL-02+ (amplía PL-02, que pasa de 2 a 3 h): registrar DT-45…DT-74 y corregir unos 40 desajustes | 3 | **hecho el 2026-11-08** | 74 filas bien formadas; 9 de DT-45…DT-53; `owasp.md` sin «implementados y probados»; `apis.md` sin HS256; ningún enlace relativo roto |
| AU-1: el CI de GitHub equivale a `ci-local.sh` (DT-55) | 1 | **hecho el 2026-11-08** | `pruebas/seguridad/paridad_ci.sh` en verde (detecta 7 defectos introducidos) y el paso real de Trivy escanea las 6 imágenes aunque la primera falle. El CI remoto **no se ejecutó**: nunca se ha ejecutado (DT-01) |
| AU-2: registro de eventos de seguridad (DT-54, A09) | 2 | pendiente | `LOGGING` en JSON; logger `seguridad` para accesos fallidos, bloqueos, 401 y 403; pruebas con `caplog`; ningún correo en claro |
| AU-3: validadores de contraseña completos (cierra DT-04) | 0,5 | **hecho el 2026-11-08** | 7 pruebas en rojo y luego en verde; cuatro mutaciones las hacen fallar; núcleo 110 passed y 9 xfailed |
| AU-4: cabeceras de Nginx (DT-06) | 0,5 | **hecho el 2026-11-08** | `cabeceras_del_proxy.sh` en verde (rojo antes) y cuatro mutaciones de la configuración la hacen fallar. Cierra también el hueco de P-S09 sobre `/api/interno/` |

**Horas pendientes tras esta ampliación: 18 h** (PL-14a 2, PL-19b 1, PL-20 1, AU-2 2, AU-3 0,5, AU-4 0,5, PL-12 4, PL-13 4, PL-14b 1, PL-17 2) frente a 32 h de capacidad del 09 al 12 (4 días × 8 h): reserva de 14 h [Supuesto: el día 08 queda cerrado]. Orden recomendado: PL-20 primero (es la tarea con más incertidumbre y no depende de nada), después PL-19b, PL-14a, AU-2 a AU-4, PL-12 a PL-14b y PL-17.

**Ajuste propuesto a D-20 (pendiente de decisión):** como el plan va por delante, el corte pactado pasa del cierre del lunes 09 al cierre del miércoles 11: si PL-13 no está en verde, PL-13 y PL-14b pasan a v0.1.1 y CQ-07 sale de v0.1.0. No se recorta ninguna tarea de seguridad.

**Pospuesto a v0.1.1 por esta auditoría:** DT-05, DT-56 a DT-70 salvo los que arriba se hacen, DT-72 a DT-74; la lista de hosts permitidos de C-04 (DT-47) hasta que exista el adaptador del modelo de lenguaje (D-05).

### 4.2 Rebanadas de cierre (plan del 2026-11-09)

Siguen el orden de ejecución; cada una incluye código, prueba, documentación y CI.

| Rebanada | Qué | h | Estado |
|---|---|---|---|
| S1 | Higiene: admin de máquinas (R1, defecto real), ruff `F,E9` en `ci-local.sh` y en el CI, imports sin usar, comentarios obsoletos | 1 | **hecha el 2026-11-09**: 8 pruebas nuevas del admin (núcleo 118 passed y 9 xfailed), `lint.sh` en verde y en rojo ante un import sin usar y un nombre sin definir, Semgrep 0 hallazgos ERROR |
| S2 | AU-2: registro de eventos de seguridad (DT-54) | 2 | **hecha el 2026-11-09**: 12 pruebas nuevas en el núcleo (130 passed) y 4 por servicio; 17 mutaciones las hacen fallar; falsificación de tokens con 60 casos, Semgrep 0 hallazgos ERROR; límite: DT-82 |
| S3 | PL-12: `Borrador` y `Aprobacion` | 4 | **hecha el 2026-11-09**: 23 pruebas nuevas (núcleo 153 passed y 9 xfailed); 10 mutaciones las hacen fallar; migraciones que se revierten y se reaplican con los roles reales; `svc_django` crea y actualiza pero no borra. El 404 de la API (P-S02 completo) llega con S4 |
| S4 | PL-13: aprobar y rechazar con transacción, bloqueo y bitácora | 4 | **hecha el 2026-11-10**: 37 pruebas nuevas (núcleo 190 passed y 9 xfailed); concurrencia real con dos conexiones; nueve mutaciones las hacen fallar; funciona con `svc_django`; DT-38 hecha |
| S5 | PL-14b: matriz de denegación con las rutas nuevas | 1 | **hecha el 2026-11-14**: las dos rutas entraron en la matriz en S4; P-S06 etiquetada como parcial en las pruebas de ms-agentes (135 passed, 15 xfailed) y en `owasp.md` |
| S7a | Guarda por hash contra la divergencia de las copias de seguridad | 1 | **hecha el 2026-11-14**: `pruebas/seguridad/copias_identicas.sh` en `ci-local.sh` y en el CI; tres mutaciones (una copia alterada en cada grupo) la hacen fallar; la paridad del CI falla si se quita el paso. **Sustituida el 2026-11-15 (S2, ADR 0023):** el código se genera desde `libs/seguridad_servicio/` y `generar-seguridad.py --comprobar` cubre lo mismo y además una copia ausente o sobrante. Alineación del verificador del núcleo (`pyme` a `pyme_id`, `set` a `frozenset`): hecha |
| S6 | PL-17: verificación de la entrega | 2 | **hecha el 2026-11-14** (con tu confirmación): imágenes reconstruidas, migraciones aplicadas con `migrar-nucleo.sh`, `instalar.sh` y reinicio de django, los tres servicios y el proxy; pruebas sobre la pila viva en verde (`claves_de_servicio`, `falsificacion_jwt`, `aislamiento_bd`, `p_s09`, `p_s12`, `montajes`, `modo`); `ci-local.sh --seguridad` completo, con dos hallazgos nuevos corregidos (libxslt, `opentelemetry-api`); filas CQ-06 a CQ-09 en `iso25012-25040.md` §3 |
| S1 (plan de arquitectura) | Cierre real en la pila viva: respaldo, imágenes, migraciones, secretos y reinicio | 2 | **hecha el 2026-11-16** (con confirmación escrita del responsable, sin detalles de host ni ventana en el registro): respaldo cifrado y simulacro de restauración con las mismas filas (19 y 4 tablas); imágenes construidas desde el árbol y etiquetadas `:previo`; `secretos.sh` sin rotar nada; migración `cuentas.0003` aplicada; `instalar.sh` y reinicio de django, los tres servicios y el proxy; aceptación en verde (`claves_de_servicio`, `falsificacion_jwt`, `aislamiento_bd`, `p_s09`, `p_s12`, `roles_y_migraciones`) y `GET /api/v1/salud` → `{"estado": "ok"}` (proxy en `8443`) |

| S3 (observabilidad) | Correlación `X-Request-ID` y registro JSON único en proxy, núcleo y servicios (DT-07, DT-82) | 3 | **hecha el 2026-11-18 en `area/observabilidad`**: librerías 34 + 35 passed; núcleo y los tres servicios en verde; `p_s21_correlacion.sh` en un proxy desechable (ID autoritativo, línea JSON sin query, 404 e inyección escapada); mutaciones en cada pieza; ADR 0024 |
| S3/S-04 en la pila viva | Desplegar correlación, envelope JSON y escritor único de bitácora | 1 | **hecha el 2026-11-19** (frase escrita «procede», ventana inmediata; antes se recuperó la pila, que estaba caída desde el reinicio por Podman 6.2/crun 1.31 y la falta de `Tmpfs=/run/secrets`): respaldo cifrado (19 y 4 tablas); imágenes construidas desde el árbol y las anteriores etiquetadas `:previo-s3`; `bitacora.0005` aplicada; reinicio de django, los tres servicios y el proxy; aceptación: `/salud` y `/api/v1/salud` 200, `X-Request-ID` autoritativo y distinto por petición, mismo ID en proxy y django, envelope JSON sin PII en los cinco, `request_id` con default `''` en la base. El evento real de bitácora no se ejecutó por falta de credenciales; lo cubren las pruebas |

**Pendiente: 0 h** (S5, S7a y S6 hechas el 2026-11-14) frente a 16 h de los días 11 y 12; el corte pactado del miércoles 11 ya no aplica a S4, que está en verde. S7b, la limpieza estructural, va a v0.1.1 (DT-75 a DT-81).

## 5. Funcionalidad nueva
| Capacidad | Alcance en v0.1.0 | Alcance posterior | Componentes afectados | Riesgos y mitigación |
|---|---|---|---|---|
| **A.** Registro de máquina por número de serie (RF-14 propuesto, HU-16) | Ninguno (no cabe tras los bloqueantes). Componentes ya están en RF-03 | v0.1.1: `numero_serie`, `fabricante`, `modelo`, `fecha_compra` en `Maquina`, modelo `Componente` (RF-03) e historial de solo inserción con encadenamiento por hash (cada evento guarda el hash del anterior), con el mismo patrón que la bitácora (P-S08). ADR 0017 por aprobar | C-03 (`activos`, migraciones), C-01 (P2), `docs/contratos/nucleo.openapi.yaml` | **Blockchain no resuelve un problema actual:** hay un solo operador y no hay partes que desconfíen entre sí. La tabla de solo inserción con cadena de hash detecta alteraciones con menos piezas. Se justificaría si varias organizaciones independientes (PYMES, fabricantes, aseguradoras) tuvieran que verificar el historial sin confiar en el operador. Riesgos: aislamiento al transferir una máquina entre PYMES; unicidad del número de serie (D-15). Prueba P-S15: UPDATE o DELETE rechazados y un eslabón alterado detectado |
| **B.** Catálogo de fichas técnicas por modelo (RF-15 propuesto, HU-17) | Ninguno | v0.1.1: modelo `FichaTecnica` (fabricante, modelo, fuente, fecha de consulta, contenido estructurado, estado borrador/aprobada/rechazada, aprobada por) con metadatos del ADR 0016 | C-03 (modelo nuevo, permisos), C-01, contratos | ¿Catálogo global o por PYME, y quién aprueba (D-16)? Uno global editable por PYMES rompe el aislamiento. Prueba P-S16: una ficha no aprobada nunca se usa como fuente |
| **C.** Búsqueda web del agente con lista blanca (RF-16 propuesto, HU-18, herramienta T-06, entidad E-03) | Ninguno | v0.2: puerto `BuscadorDeFichas` en C-04 con adaptador que solo acepta `https`, hosts exactos de la lista, sin redirecciones y con tamaño y tiempo máximos; el resultado solo crea un **borrador** de ficha (B) | C-04 (puerto, adaptador, grafo), red `salida`, Matriz §6.2/§6.3 (T-06, alcance de SA-02), ADR 0009 revisado (ADR 0018 por aprobar) | Inyección indirecta desde la página (LLM01): el contenido es dato, se extrae a un esquema estricto, sin herramientas de escritura en el mismo paso y con aprobación humana. Exfiltración por la URL: la consulta lleva solo fabricante y modelo, nunca datos de la PYME. Términos de uso y `robots.txt`: revisión humana por dominio antes de añadirlo (D-17). Hoy no hay lista de hosts ni filtro de salida (A-3, A-2): van antes. Depende de D-05. Pruebas: P-S17 (dominio fuera de lista rechazado) y P-A06 (texto malicioso en la página no cambia las herramientas) |
| **D.** Recomendación con citas y ahorro estimado (RF-17 propuesto, HU-19) | Ninguno | v0.2: cálculo determinista en el dominio de C-04 (el LLM no calcula cifras, solo cita); se muestra como estimación con su fórmula y supuestos | C-04 (dominio), C-03 (costo por hora de paro por máquina), C-01 (P4) | No hay fuente de costos (D-18). Riesgo de sobreconfianza (LLM09): cifras sin fórmula visible. Prueba P-U10: estimación igual al cálculo manual; P-A07: cada recomendación cita IDs reales. Depende de RF-07 real y RF-10 |

## 6. Pospuesto
| Tarea | Versión destino | Motivo |
|---|---|---|
| `manage.py check --deploy` limpio y `LOGGING` sin secretos (PL-11, DT-05) | v0.1.1 | Capacidad recalculada desde 2026-11-07: no cabe; no afecta autenticación, autorización ni aislamiento (decisión del responsable, 2026-11-07) |
| Unidad del simulador sin `--inseguro-dev` (PL-16, DT-11) | v0.1.1 | Ídem |
| Cabeceras de seguridad de Nginx y prueba de 429 (DT-06) | v0.1.1 | No cabe; no afecta autenticación, autorización ni aislamiento |
| Salida a internet de `borde` y lista de hosts de C-04 (A-2, A-3) | v0.1.1 | No es bloqueante según la regla a; sí es requisito previo de C |
| Puerto 443 o documentación a 8443 (A-4) | v0.1.1 | Necesita decisión (D-19) |
| Autenticación de la app: login, reautenticación y logout (A-6, A-7) | v0.1.1, antes de cualquier funcionalidad de la app | La app no se entrega en v0.1.0 (D-14); no se puede verificar sin Flutter |
| Accesibilidad y Atomic Design de la app (A-9, DT-34, DT-35, DT-43) | v0.1.1 | Requiere Flutter y personas |
| Imágenes por digest, límites de recursos (DT-09, DT-10) | v0.1.1 | No cabe |
| Respaldo y restauración (DT-39) | v0.1.1 | No cabe; no afecta a los CQ de v0.1.0 |
| Escaneo programado, auditoría programada de dependencias y `SECURITY.md` (DT-40, DT-41, DT-42) | v0.1.1 | PL-03 y PL-20 ejecutan los escaneos una vez; programarlos en el CI no cabe |
| Escaneo dinámico OWASP ZAP (parte de P-S11, CQ-08) | v0.1.1 | Necesita la pila completa levantada con TLS y autenticación; estimado 3 a 4 h [Supuesto] que no caben (D-21, propuesta) |
| Formatos del ADR 0016: problem+json y UTC (DT-22) | v0.1.1 | ADR aprobado el 2026-11-09 (D-22); el cambio de formato de errores no cabe en v0.1.0 |
| Alertas internas y disparo del cálculo (DT-16, DT-23, RF-06) | v0.2 | Depende de la decisión de alerta por ciclo o por episodio y del modelo real |
| Diagnóstico con LLM, T-03…T-05, tablero y notificaciones (RF-07, RF-08, RF-10, RF-12, DT-17, DT-19) | v0.2 | Depende de D-05 |
| Sincronización sin conexión (RF-13, DT-16) | v0.2 | RF-13 es propuesto (Should) |
| TLS interno (DT-08) | v0.2 | No cabe |
| Funcionalidad A y B | v0.1.1 | No cabe tras los bloqueantes |
| Funcionalidad C y D | v0.2 | Dependen de D-05, A-2, A-3, B y RF-10 |

## 7. Decisiones pendientes
| Decisión | Opciones | Recomendación | Fecha límite | Qué se bloquea si no se decide |
|---|---|---|---|---|
| D-12 Regla de liberación de v0.1.0 | (1) Mantener CQ-01 = 1.00; (2) v0.1.0 = CQ-06, CQ-07, CQ-08 y CQ-09, con CQ-01 en v0.2 | (2): CQ-01 no cabe (HU de RF-06…RF-12 dependen de D-05) | **Decidida el 2026-11-07: opción (2)** | Nada: el corte queda fijado en esta versión del plan |
| D-13 Corrección de A-1 | (1) Firma Ed25519 por cuenta (ADR 0006 v2); (2) clave HMAC por pareja llamador-servicio, sin dependencia nueva; (3) aceptar el riesgo | (1); (2) si no hay red para añadir `cryptography` | **Decidida el 2026-11-07: opción (1), firma Ed25519 por cuenta** | Nada si PL-04 confirma que `cryptography` se instala; si no, se vuelve a decidir (opción 2) |
| D-14 La app en v0.1.0 | (1) Fuera de v0.1.0 (sin login no maneja credenciales); (2) dentro, con login, reautenticación y logout verificados por el usuario con Flutter | (1) | **Decidida el 2026-11-07: opción (1), la app fuera de v0.1.0** | Nada |
| ADR 0016 (formatos y metadatos) | Aprobar, cambiar o rechazar | Aprobar | 2026-11-10 | **Decidido el 2026-11-09: aprobado (D-22)**. Desbloquea PL-12 |
| D-15 Unicidad del número de serie | Único por PYME; único global con transferencia | Único global con transferencia registrada | Antes de v0.1.1 | Funcionalidad A |
| D-16 Catálogo de fichas | Global aprobado por R-05; por PYME aprobado por R-02 | Por PYME en v0.1.1 | Antes de v0.1.1 | Funcionalidad B |
| D-17 Lista de dominios de fabricantes | Lista cerrada con revisión de términos; sin búsqueda web | Lista cerrada, revisada por una persona | Antes de v0.2 | Funcionalidad C |
| D-18 Fuente de costos para el ahorro | Costo por hora capturado por la PYME; tarifa de referencia | Capturado por la PYME | Antes de v0.2 | Funcionalidad D |
| D-19 Puerto público | 443 (requiere `net.ipv4.ip_unprivileged_port_start` en rootless); documentar 8443 | Documentar 8443 en v0.1.0 | 2026-11-12 | RNF-01 y P-S09 |
| D-20 Capacidad tras PL-18, PL-19 y PL-20 | (1) Usar la reserva (queda 5,0 h) con el corte pactado; (2) mover PL-14b o PL-17 a v0.1.1; (3) entrega el 2026-11-13 | (1) | 2026-11-07 | **Decidida el 2026-11-09: opción (1) con el corte al cierre del miércoles 11** (Matriz §7, D-20) |
| D-21 Escaneo dinámico (ZAP) en CQ-08 | (1) Diferir a v0.1.1 y declarar CQ-08 y RNF-04 parciales; (2) incluirlo y mover la entrega | (1) | 2026-11-09 | **Decidida el 2026-11-09: opción (1)** (Matriz §7, D-21) |

## 8. Supuestos
- Supuesto: el 2026-11-07 cuenta como día completo de 8 h y la entrega es al final del 2026-11-12 (6 días, 48 h).
- Supuesto: las estimaciones son propias; no hay velocidad histórica medida.
- Supuesto: hay red para consultar la versión estable de `cryptography`, regenerar `uv.lock` y descargar las imágenes de Semgrep, gitleaks y Trivy. El 2026-11-04 el proxy rechazó varios dominios; si PyPI o docker.io también fallan, PL-03 y PL-04 se bloquean y D-13 se vuelve a decidir (clave HMAC por pareja llamador-servicio).
- Supuesto: PyJWT 2.15.1 con `cryptography` admite EdDSA; verificar al instalar.
- Supuesto: PL-18, PL-19 y PL-20 se estimaron en 1, 2 y 1 h. Que exista un digest de Debian corregido es Supuesto (PL-19s lo comprueba). El coste de ZAP (3 a 4 h) es Supuesto. La reserva efectiva es de 5,0 h; si aparece un hallazgo crítico nuevo, se aplica el corte pactado.
- Las decisiones D-12, D-13 y D-14 las tomó el responsable el 2026-11-07. El 2026-11-09 aprobó el plan de cierre, con lo que quedan decididas D-20, D-21 y D-22 a D-27 (ADR 0016 incluido).
- Los identificadores nuevos (RF-14…RF-17, HU-16…HU-19, D-12…D-21, T-06, E-03, P-S15…P-S17, P-U10, P-A06, P-A07, ADR 0017 y 0018, PL-xx, PL-19a/19s/19b) son propuestas. PL-xx son tareas de este plan, no requisitos.
