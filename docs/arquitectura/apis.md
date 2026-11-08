# Catálogo de APIs

Contrato máquina-legible: `docs/contratos/nucleo.openapi.yaml` (C-03, generado con `infra/scripts/contrato.sh`; el esquema **no** se publica por el proxy, API9:2023). Este catálogo cubre además los tres microservicios FastAPI, cuyo OpenAPI se exporta a `docs/contratos/ms-<servicio>.openapi.json` con `infra/scripts/contratos-servicios.sh` (§8).

## 1. Superficie pública (solo por el proxy, puerto 443)

| Ruta pública | Destino | Quién llama | Autenticación |
|---|---|---|---|
| `/api/…` | C-03 Django | App Flutter | JWT de usuario (15 min) + refresco (8 h) |
| `/ingesta…` | C-06 ms-telemetría | Simulador / dispositivos | Token por dispositivo (hash en BD) |
| cualquier otra | — | — | 404 (`infra/proxy/nginx.conf.tpl`) |

Límites (API4:2023, `[meta propuesta]`): `/api` 20 req/s (ráfaga 40), `/ingesta` 50 req/s (ráfaga 100); exceso → 429.

## 2. C-03 Núcleo (Django + DRF) — `/api`

| Método y ruta | Rol / cuenta | Estado |
|---|---|---|
| `POST /api/v1/auth/token/`, `POST /api/v1/auth/refresh/` (rota el refresh), `POST /api/v1/auth/logout/` (lista negra) | todos | implementado |
| `GET /api/v1/maquinas/`, `GET /api/v1/maquinas/{id}/` | R-01, R-02, R-04 | implementado |
| `POST /api/v1/paros/sincronizar/` | R-04 (solo Android) | **501** (HU-13) |
| `POST /api/interno/v1/alertas/` | SA-03 | **501** (HU-05) |
| `GET /api/v1/salud` | — | implementado |
| Alta de máquina/umbral/catálogo | R-01, R-02 | solo admin (`/api/admin/`, deshabilitado por defecto) |
| Paros (CRUD), alertas, diagnósticos, borradores, aprobación, tablero, notificaciones, bitácora | según Matriz §6.1 | **sin endpoint** |

Reglas comunes: permisos por rol en cada vista (`roles_por_accion`, denegar por defecto); recurso de otra PYME → 404; serializadores con campos explícitos (API3:2023).

## 3. C-06 ms-telemetría — interno `/v1`

| Método y ruta | Cuenta | Descripción |
|---|---|---|
| `POST /v1/ingesta/lecturas` (201) | token de dispositivo (SA-05) | Valida y guarda una lectura; 422 inválida, 403 token ajeno |
| `GET /v1/lecturas` | SA-01, SA-02, SA-03 con alcance `lecturas:leer` y `pyme` del token igual a la consulta | Lecturas por PYME/máquina/ventana (máx. 30 días, hasta 5000) |
| `GET /v1/salud` | — | Salud |

## 4. C-05 ms-predicción — interno `/v1`

| Método y ruta | Cuenta | Descripción |
|---|---|---|
| `GET /v1/riesgo?pyme_id&maquina_id` | solo SA-02 con alcance `riesgo:leer` y `pyme` del token | Último puntaje; 404 si aún no existe |
| `GET /v1/salud` | — | Salud |

El cálculo periódico (cada 15 min) y la creación de alertas dependen del modelo real (hoy `ModeloPlaceholder` devuelve 0.0).

## 5. C-04 ms-agentes — interno `/v1`

| Método y ruta | Cuenta | Descripción |
|---|---|---|
| `POST /v1/diagnosticos` | solo SA-01 con alcance `diagnosticos:iniciar` y `pyme` del token | Inicia el grafo para una alerta; devuelve `ResultadoDeEjecucion` (`completo` / `incompleto`) |
| `GET /v1/salud` | — | Salud |

Herramientas hacia otros servicios (únicas vías de acción, Matriz §6.3): T-01 → C-06, T-02 → C-05 (reales); T-03, T-04, T-05 → C-03 (**sin endpoint**, lanzan `NotImplementedError`).

## 6. Autenticación entre servicios (D-07, ADR 0006)

Verificado en el código (`adaptadores/entrada/seguridad.py` de cada FastAPI): cada llamada lleva un JWT HS256 firmado con la clave de la cuenta que declara en `sub` (Podman secret `CLAVE_SA_0x`), con `exp` obligatorio y los claims `scope` y `pyme`. El endpoint exige además que la cuenta esté en su lista permitida, que tenga el alcance y que `pyme` coincida con la PYME consultada. El ADR 0006 sigue marcado «propuesta» aunque el código ya lo implementa: pendiente de pasarlo a «aceptada». La red `app` va en HTTP (TLS interno es deuda).

## 7. Convenciones

- Versión en la ruta (`/v1`); solo v1 publicada (API9:2023).
- Errores genéricos al cliente, detalle en logs (A10:2025).
- Entrada validada con Pydantic (`extra="forbid"`) o serializadores DRF.
- Un cambio de contrato exige actualizar este catálogo, el OpenAPI y las pruebas de integración del consumidor en el mismo cambio.

## 8. Exportar contratos

- C-03: `infra/scripts/contrato.sh` → `docs/contratos/nucleo.openapi.yaml`.
- C-04, C-05, C-06: `infra/scripts/contratos-servicios.sh` (requiere las imágenes construidas) → `docs/contratos/ms-telemetria|ms-prediccion|ms-agentes.openapi.json`. Se ejecuta en una imagen sin red y con dependencias vacías: solo describe rutas.

Los esquemas generados solo reflejan códigos 2xx y 422; los demás de §3–§5 (403 token ajeno, 404, 401 sin firma válida) los emiten las dependencias de seguridad y no aparecen en el OpenAPI. El formato de error común es `{"detalle": "..."}`.
