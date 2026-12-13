# Catálogo de APIs

Contrato máquina-legible: `docs/contratos/nucleo.openapi.yaml` (C-03, generado con `infra/scripts/contrato.sh`; el esquema **no** se publica por el proxy, API9:2023). Este catálogo cubre además los tres microservicios FastAPI, cuyo OpenAPI se exporta a `docs/contratos/ms-<servicio>.openapi.json` con `infra/scripts/contratos-servicios.sh` (§8).

## 1. Superficie pública (solo por el proxy, puerto 8443 documentado; el objetivo 443 queda fuera del alcance del 30-nov, D-19/DT-48, Matriz §9.2)

| Ruta pública | Destino | Quién llama | Autenticación |
|---|---|---|---|
| `/api/…` | C-03 Django | App Flutter | JWT de usuario (15 min) + refresco (8 h) |
| `/ingesta…` | C-06 ms-telemetría | Simulador / dispositivos | Token por dispositivo (hash en BD) |
| cualquier otra | — | — | 404 (`infra/proxy/nginx.conf.tpl`) |

Límites (API4:2023, `[meta propuesta]`): `/api` 20 req/s (ráfaga 40), `/ingesta` 50 req/s (ráfaga 100); exceso → 429.

## 2. C-03 Núcleo (Django + DRF)

Roles humanos vigentes: **R-01 Administrador** (reúne los antiguos R-01, R-02 y R-03) y **R-04 Técnico**; R-05 es el Operador de plataforma, fuera de la PYME (D-33, ADR 0021). No existen R-02 ni R-03.

### 2.1 Superficie de usuario — `/api/v1`

| Método y ruta | Rol | Estado |
|---|---|---|
| `POST /auth/token/`, `POST /auth/refresh/` (rota el refresh), `POST /auth/logout/` (lista negra), `GET /auth/yo/` | todos | implementado |
| `GET /maquinas/`, `GET /maquinas/{id}/` | R-01, R-04 | implementado (lectura) |
| `GET /hoy/` | solo R-01 | implementado: cola priorizada en el servidor (decisión, operación, mantenimiento, análisis) con error por grupo. `mantenimiento` son las Notificaciones no leídas del Modo Básico (ADR 0062) |
| `POST /maquinas/` | solo R-01 | implementado (Matriz §9.5, ADR 0038): alta con serie única por PYME; `umbral` opcional (0.70 si se omite, ADR 0062); el admin Django sigue deshabilitado |
| `GET /paros/`, `GET /paros/{id}/`, `POST /paros/` | R-01, R-04 | implementado (RF-05) |
| `GET /paros/?maquina_id=&limite=&offset=` | R-01, R-04 | implementado: historial paginado por máquina (RF-21), máx. 100 por página |
| `POST /paros/importar/` | R-01 | implementado (RF-18): CSV con vista previa y una entrada de bitácora |
| `POST /paros/sincronizar/` | R-04 (solo Android) | implementado: lote idempotente por UUID, dos tiempos, servidor prevalece; la app muestra la cola offline y envía al reconectar |
| `GET /alertas/`, `GET /diagnosticos/` | R-01, R-04 | implementado: listados filtrados por PYME (ADR 0033) |
| `GET /bitacora/` | R-01 | implementado: bitácora de solo inserción (RF-11) |
| `POST /bitacora/` | R-01, R-04 | implementado: bitácora técnica por máquina (RF-20) |
| `GET /componentes/`, `GET /repuestos/` (detalle incluido) | R-01, R-04 | implementado: panel de componentes por PYME (ADR 0033) |
| `POST /componentes/`, `POST /repuestos/`, `PATCH/{id}`, `POST /{id}/desactivar` | solo R-01 | implementado: CRUD con baja lógica (RF-23, ADR 0034); 404 si es ajeno |
| `GET /informes/tecnico/?maquina_id=` | R-01, R-04 | implementado: Markdown (RF-22) con nota técnica de la bitácora; 404 si la máquina es ajena |
| `POST /borradores/{id}/aprobar/`, `POST /borradores/{id}/rechazar/` | solo R-01 | implementado: una decisión por borrador, 409 si ya se decidió, 404 si es de otra PYME; un token de servicio recibe 401 |
| `GET /salud` | — | implementado |
| `GET /notificaciones/`, `GET /notificaciones/sin-leer/`, `POST /notificaciones/{id}/leer/` | R-01, R-04 | implementado (RF-12 in-app, ADR 0036): sin push |
| Tablero O-01…O-04 (RF-25) | — | fuera del alcance (Matriz §9.2) |

Reglas comunes: permisos por rol en cada vista (`roles_por_accion`, denegar por defecto); recurso de otra PYME → 404; serializadores con campos explícitos (API3:2023). El admin Django sigue deshabilitado por defecto; el alta de máquinas se hace por `/api/v1/maquinas/` (ADR 0038).

### 2.2 API interna entre servicios — `/api/interno/v1`

Nunca se publica en el proxy. La PYME la fija el token firmado (SA-02 o SA-03), nunca el cuerpo.

| Método y ruta | Cuenta / alcance | Estado |
|---|---|---|
| `POST /alertas/` | SA-03 · `alertas:crear` | implementado: crea una `Alerta` solo si el puntaje supera el umbral |
| `GET /paros/?maquina_id=&desde=&limite=` (T-03) | SA-02 · `paros:leer` | implementado: historial de la máquina de la alerta |
| `GET /repuestos/?texto=` (T-04) | SA-02 · `catalogo:leer` | implementado: catálogo de la PYME, solo repuestos activos |
| `GET /fichas/?marca=&modelo=` (T-06) | SA-02 · `fichas:leer` | implementado: ficha y componentes aprobados; 404 sin ficha |
| `POST /borradores/` (T-05) | SA-02 · `borradores:crear` | implementado: `Borrador` con FK a `Alerta` y `Repuesto`, límite de monto y bitácora de agente; 409 si la alerta ya originó uno |

## 3. C-06 ms-telemetría — interno `/v1`

| Método y ruta | Cuenta | Descripción |
|---|---|---|
| `POST /v1/ingesta/lecturas` (201) | token de dispositivo (SA-05) | Valida y guarda una lectura; 422 inválida, 403 token ajeno |
| `GET /v1/lecturas` | SA-01, SA-02, SA-03 con alcance `lecturas:leer` y `pyme` del token igual a la consulta | Lecturas por PYME/máquina/ventana (máx. 30 días, hasta 5000) |
| `GET /v1/rechazos/resumen?pyme_id&desde&hasta` | SA-01, SA-02, SA-03 con alcance `lecturas:leer` y `pyme` del token | Aceptadas, rechazadas y motivos por Máquina (ND-03); alimenta la calidad visible del panel |
| `GET /v1/lecturas/ultimas?pyme_id` | SA-01, SA-02, SA-03 con alcance `lecturas:leer` y `pyme` del token igual a la consulta | Última marca de tiempo por Máquina de la PYME (una fila por Máquina, sin ventana); C-03 la usa para el Modo y la antigüedad (DT-86) |
| `GET /v1/salud` | — | Salud |

## 4. C-05 ms-predicción — interno `/v1`

| Método y ruta | Cuenta | Descripción |
|---|---|---|
| `GET /v1/riesgo?pyme_id&maquina_id` | solo SA-02 con alcance `riesgo:leer` y `pyme` del token | Último puntaje persistido en `pg-riesgo`; 404 si aún no existe |
| `GET /v1/salud` | — | Salud |
| `POST /v1/lote` | temporizador interno, con `X-Lote-Clave` | Dispara el lote con las máquinas que devuelve C-03; 503 si no hay clave configurada, 401 si es errónea |

El cálculo usa `ModeloRedNeuronal` (`riesgo-v1`, versionado y con `sin_evidencia` sin lecturas). El disparo lo hace `infra/quadlet/ms-prediccion.timer` cada 15 minutos contra `POST /v1/lote`; la creación de la `Alerta` la hace C-03 por `POST /api/interno/v1/alertas/` con SA-03 (DT-23 cerrado, ADR 0014 y ADR 0055). Cada resultado se registra en `pg-riesgo`. El plazo de 60 s sigue sin medir (CQ-03). Métricas y límites: `calidad/model-card.md`.

## 5. C-04 ms-agentes — interno `/v1`

| Método y ruta | Cuenta | Descripción |
|---|---|---|
| `POST /v1/diagnosticos` | solo SA-01 con alcance `diagnosticos:iniciar` y `pyme` del token | Inicia el grafo para una alerta; devuelve `ResultadoDeEjecucion` (`completo` / `incompleto`) |
| `GET /v1/salud` | — | Salud |

Herramientas hacia otros servicios (únicas vías de acción, Matriz §6.3): T-01 → C-06, T-02 → C-05, y T-03 a T-06 → C-03 (implementadas en §2.2). AG-05 «Conocimiento de máquina» solo consulta la ficha aprobada por R-01 (ADR 0030/0031); `numero_serie` se enmascara antes de NIM (ADR 0032).

E-01 es NVIDIA NIM con cadena de fallback y API key leída del Podman secret `nim_api_key` (ADR 0028). RNF-06 se cumple con `TrazadorEnLog` y enmascarado previo; LangSmith es opcional y no se usa en producción.

## 6. Autenticación entre servicios (D-07, ADR 0006)

Verificado en el código (`adaptadores/entrada/seguridad.py` de cada FastAPI y `nucleo/aplicaciones/internos/autenticacion.py`), según el ADR 0006 v2 (aceptada el 2026-11-07): cada llamada lleva `Authorization: Bearer <JWT>` firmado con **Ed25519** por la cuenta que firma (SA-01, SA-02 o SA-03), con cabecera `alg=EdDSA` y `kid=<cuenta>`, y los claims `sub`, `scope`, `pyme` y `exp` (5 minutos), todos obligatorios. El verificador elige la clave pública por `kid`, acepta solo `EdDSA`, exige que `sub` sea igual a `kid` y que `pyme` sea un entero; todo fallo da el mismo 401. Después, el endpoint exige que la cuenta esté en su lista permitida, que tenga el alcance y que `pyme` coincida con la PYME consultada. Cada contenedor monta solo las claves que necesita (privada de la cuenta que firma y públicas de quien lo llama, `uid=10001`, `mode=0400` en las privadas); lo comprueba `pruebas/seguridad/montajes_de_claves.sh` y `falsificacion_jwt.sh` prueba que un token firmado con la privada de X para la cuenta Y da 401. El emisor sigue fijando `pyme`: un servicio comprometido puede actuar sobre cualquier PYME con el alcance de su propia cuenta. La red `app` va en HTTP (TLS interno es deuda, DT-08). Deuda pendiente: `aud`, `iss` y `jti` (DT-62) y `Ed25519` en lugar de `EdDSA` (DT-72).

## 7. Convenciones

- Versión en la ruta (`/v1`); solo v1 publicada (API9:2023).
- Errores genéricos al cliente, detalle en logs (A10:2025).
- Entrada validada con Pydantic (`extra="forbid"`) o serializadores DRF.
- Los cuatro contratos están congelados en T0: `contratos/CONGELADOS.md` fija su SHA-256 y `pruebas/contratos_congelados.sh` falla si hay deriva (Matriz §9.4).
- Un cambio de contrato exige actualizar este catálogo, el OpenAPI, `CONGELADOS.md` y las pruebas de integración del consumidor en el mismo cambio.

## 8. Exportar contratos

- C-03: `infra/scripts/contrato.sh` → `docs/contratos/nucleo.openapi.yaml`.
- C-04, C-05, C-06: `infra/scripts/contratos-servicios.sh` (requiere las imágenes construidas) → `docs/contratos/ms-telemetria|ms-prediccion|ms-agentes.openapi.json`. Se ejecuta en una imagen sin red y con dependencias vacías: solo describe rutas.

Los esquemas generados solo reflejan códigos 2xx y 422; los demás de §3–§5 (403 token ajeno, 404, 401 sin firma válida) los emiten las dependencias de seguridad y no aparecen en el OpenAPI. El formato de error común es `application/problem+json` (RFC 9457): `type` (`about:blank`), `title`, `status`, `detail` y, como extensiones, `campos` o `errores` (ADR 0016, DT-22).
