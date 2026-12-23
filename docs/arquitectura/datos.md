# Datos: modelo, diccionario, entradas y ciclo de vida

Fuente de verdad del esquema: `nucleo/aplicaciones/*/models.py` (C-07) y `servicios/ms-telemetria/src/ms_telemetria/adaptadores/salida/tablas.py` (C-08, migración `migraciones/versiones/0001_inicial.py`). Si este documento y el código difieren, manda el código y se corrige el documento. Vocabulario: `CONTEXT.md`. Requisitos: `docs/MATRIZ_TRAZABILIDAD.md`.

**Estado del esquema (30-nov-2026).** En C-07: PYME, Usuario (R-01, R-04 y R-05; los códigos R-02 y R-03 se retiraron, D-33), Máquina con metadatos de ficha (ADR 0032), Paro, Alerta, Diagnóstico, Evidencia, Componente y Repuesto con aprobación y ficha técnica (ADR 0030/0034), Entrada de bitácora (con `maquina` y `referencia`, D-26), Borrador con FK a Alerta y Repuesto (ADR 0029) y Aprobación, Intento de acceso y lista negra de tokens.

**Modelo añadido en la ampliación:** `Notificacion` en C-07 (RF-12 in-app, ADR 0036; Matriz §9.5). El informe técnico (RF-22) sigue siendo Markdown generado en C-03, con la nota técnica de la bitácora. C-08 guarda Dispositivo, Lectura y Rechazo.

## 1. Bases de datos y propietarios

| Base | Componente | Único que se conecta | Esquema | Roles de BD |
|---|---|---|---|---|
| `nucleo` (C-07) | PostgreSQL 18 | C-03 Django (`svc_django`) | `nucleo` | `svc_django`: SELECT/INSERT/UPDATE · `migraciones_nucleo`: dueño, solo para migrar |
| `telemetria` (C-08) | PostgreSQL 18 | C-06 ms-telemetría | `telemetria` | análogo (`infra/postgres/init-servicio.sh`) |

C-05 mantiene el último puntaje en `pg-riesgo` y lo expone por `/v1/riesgo` a SA-02 (ADR 0055). El adaptador `AlmacenPostgres` implementa el puerto `AlmacenDeRiesgo`; el de memoria queda para desarrollo y pruebas. El artefacto `riesgo-v1` está versionado; métricas y límites en `calidad/model-card.md`.

## 2. Diagrama entidad-relación

```mermaid
erDiagram
  PYME ||--o{ USUARIO : "tiene (R-01, R-04; R-05 fuera de la PYME)"
  PYME ||--o{ MAQUINA : posee
  PYME ||--o{ PARO : "aísla por PYME"
  PYME ||--o{ BITACORA_ENTRADA : "aísla por PYME"
  PYME ||--o{ COMPONENTE : "catálogo semilla"
  PYME ||--o{ REPUESTO : "catálogo semilla"
  MAQUINA ||--o{ PARO : "se detiene en"
  MAQUINA ||--o{ BITACORA_ENTRADA : "bitácora técnica (RF-20)"
  USUARIO ||--o{ PARO : registra
  USUARIO |o--o{ BITACORA_ENTRADA : "actúa (persona)"
  MAQUINA ||--o{ ALERTA : genera
  ALERTA ||--o| DIAGNOSTICO : tiene
  DIAGNOSTICO ||--o{ EVIDENCIA : cita
  ALERTA ||--o| ORDEN_BORRADOR : "origina (FK única, PROTECT)"
  REPUESTO ||--o{ ORDEN_BORRADOR : "se propone en (FK PROTECT)"
  ORDEN_BORRADOR ||--o{ APROBACION : decide
```

El riesgo se calcula por `(pyme_id, maquina_id)` en C-05 y se persiste en `pg-riesgo`, detrás del puerto `AlmacenDeRiesgo`, así que sobrevive al reinicio del servicio. El diagnóstico cita como `Evidencia` lecturas (`L-…`), paros (`P-…`), fichas (`F-…`) y componentes (`C-…`), según `CONTEXT.md`.

Telemetría (otra base; los `pyme_id`/`maquina_id` son referencias lógicas sin llave foránea entre bases):

```mermaid
erDiagram
  DISPOSITIVO ||--o{ LECTURA : envia
  DISPOSITIVO { string id PK
    int pyme_id
    int maquina_id
    string token_hash UK
    bool activo }
  LECTURA { bigint id PK
    string dispositivo_id FK
    int pyme_id
    int maquina_id
    timestamptz marca_de_tiempo
    jsonb valores
    timestamptz recibido }
  RECHAZO { bigint id PK
    string dispositivo_id
    text motivo
    timestamptz creado }
```

## 3. Diccionario de datos (implementado)

| Tabla | Campo | Tipo | Regla / restricción | Requisito |
|---|---|---|---|---|
| `pymes_pyme` | nombre | varchar(200) | único | RF-02 |
| | limite_monto | decimal(12,2) | tope por borrador (MXN) | RF-08 |
| `cuentas_usuario` | email | email | único; identifica la sesión | RF-01 |
| | rol | varchar(4) | R-01 Administrador, R-04 Técnico, R-05 Operador; R-02 y R-03 retirados (D-33) | §6.1 Matriz |
| | pyme | FK nula | `CHECK`: R-05 sin PYME; los demás con PYME | RF-02 |
| `activos_maquina` | umbral | decimal(3,2) | `CHECK` 0 ≤ umbral ≤ 1 | RF-03 |
| | (pyme, nombre) | único | nombre único por PYME | RF-03 |
| | marca, modelo, fecha_compra, numero_serie | varchar / date | metadatos de ficha; `numero_serie` único por PYME y enmascarado antes de NIM | RF-07, ADR 0032 |
| `componentes_componente` | nombre, tipo, activo | varchar / bool | único por PYME; `activo=false` es baja lógica | RF-15, RF-23 |
| | fuente, url_oficial, fecha_verificacion, aprobado | varchar / date / bool | ficha aprobada solo con los tres primeros; la aprueba R-01 | RF-15, ADR 0030 |
| `componentes_repuesto` | nombre, precio, activo | varchar / decimal / bool | único por PYME; precio en MXN; baja lógica | RF-08, RF-23 |
| `alertas_alerta` | puntaje, umbral, maquina | decimal / FK | `CHECK` 0 ≤ valor ≤ 1; creada por SA-03 si puntaje > umbral | RF-06 |
| `alertas_diagnostico` | estado, causa_probable, traza_id | varchar | uno por Alerta; `sin_evidencia_suficiente` es válido | RF-07 |
| `alertas_evidencia` | tipo, referencia | varchar | única por diagnóstico: lectura, paro, ficha o componente | RF-07, ADR 0032 |
| `paros_paro` | inicio / fin | timestamptz | `CHECK` fin nulo o fin > inicio; fin nulo = abierto | RF-05 |
| | tipo | varchar(14) | `planificado` \| `no_planificado` | RF-05 |
| | causa | varchar(200) | obligatoria; texto no confiable para agentes | RF-05, LLM01 |
| | uuid_cliente | uuid | único: idempotencia de la sincronización | RF-13 |
| | captured_at / received_at | timestamptz | el downtime usa `captured_at` | RF-13 |
| `bitacora_entrada` | actor_tipo, usuario, cuenta_servicio, accion, traza_id, creado | | solo inserción (`save` y `delete` lanzan `InmutableError`; P-S08 lo verifica en BD) | RF-11 |
| | maquina, referencia | FK nula / varchar | bitácora técnica por máquina (R-01 y R-04) y objeto afectado (`borrador:12`) | RF-20, D-26 |
| `ordenes_borrador` | alerta, repuesto | FK `PROTECT` | `alerta` única por borrador; el repuesto debe ser de la misma PYME | RF-08, ADR 0029 |
| | monto | decimal(12,2) | no mayor que `limite_monto` de la PYME al crear el borrador | RF-08 |
| `dispositivo` | token_hash | varchar(64) | solo el hash del token; único | RF-04 |
| `lectura` | valores | jsonb | de 1 a 32 pares `nombre→número finito`; nombre `^[a-z][a-z0-9_]{0,39}$` | RF-04 |
| `rechazo` | motivo | text | todo 422/403 se registra | RF-04 |

Aislamiento: cada tabla de negocio lleva `pyme`; el acceso pasa por `PymeManager` (`nucleo/nucleo_comun/pyme.py`). Ver P-S02.

## 4. Entradas de datos (inputs)

| Entrada | Origen | Canal | Validación en el borde | Rechazo |
|---|---|---|---|---|
| Lectura de condición | Simulador C-09, CSV, dispositivo | `POST /ingesta` → ms-telemetría `/v1/ingesta/lecturas` | `LecturaEntrante` (Pydantic, `extra="forbid"`): id de dispositivo, marca con zona horaria y no futura (+5 min), 1–32 valores finitos | 422 + registro agregado en `rechazo_agregado`; token de otro dispositivo → 403. El Administrador ve el agregado por Máquina en el panel (`GET /v1/rechazos/resumen`, ND-03) |
| Paro (en línea) | App | `/api` → Django | Serializador; `CHECK` de BD | 400 |
| Paro (sin conexión, Android) | App, base local cifrada | `POST /api/v1/paros/sincronizar/` | Lote de hasta 100; UUID idempotente; rol R-04 y filtro PYME; resultado por UUID (`creado`, `duplicado`, `error`); `captured_at`, `received_at` y `enviado_en` (§3.3) | Por UUID: el servidor prevalece; con reloj desfasado el paro se guarda con `requiere_revision` y queda fuera del análisis hasta que R-01 lo confirme; la app conserva los que dan `error` |
| Credenciales | App | `/api/v1/auth/token/` | simplejwt (ADR 0008) | 401; bloqueo tras 5 intentos |
| Catálogo, umbrales, máquinas | R-01 | `/api/v1/componentes/`, `/api/v1/repuestos/` y Admin de Django (deshabilitado por defecto) | Serializadores con campos por rol | 404 si es de otra PYME |
| Ficha técnica del catálogo semilla | R-01 | CRUD de componentes y repuestos | `aprobado` exige fuente, URL oficial y fecha de verificación | Sin aprobación, AG-05 no propone ficha |
| Bitácora técnica e informe | R-01, R-04 | `POST /api/v1/bitacora/`, `GET /api/v1/informes/tecnico/` | Filtro por PYME y máquina; 404 si es ajena | 403 si el rol no puede |
| Texto libre (causa del paro, nombre de repuesto) | Personas | — | Tratado como dato no confiable para el LLM | P-S05 |

RF-13 (paros sin conexión) entró en la Ola 4: `POST /api/v1/paros/sincronizar/` acepta el lote con UUID idempotente y un resultado por UUID (`nucleo/aplicaciones/paros/vistas.py:209-260`, `nucleo/tests/test_sincronizacion_de_paros.py`; Matriz §9.3 y §12).

**Simulador (C-09).** `simulador/src/simulador/generador.py` produce lecturas con semilla fija (`vibracion_mm_s` y `temperatura_c`, media/desviación supuestas) y una rampa lineal de degradación hasta `FALLA` para forzar alertas; `leer_csv` carga un CSV con columna `marca_de_tiempo` (ISO 8601 con zona horaria) y una columna numérica por variable. Envía con el token de su dispositivo; `--inseguro-dev` acepta el certificado autofirmado y solo debe usarse en desarrollo. Los datos son sintéticos y no estiman el efecto en una planta.

**Esquema de condición.** La lista de variables de condición permitidas **no está definida en las fuentes** (supuesto `MAX_VALORES = 32`). Falta fijar unidades y rangos por tipo de máquina (deuda D-T4).

**Modo Básico (ADR 0062, 2026-12-11).** Una PYME puede operar sin ninguna fila en `lectura`: la Máquina es válida con `nombre` y, opcionalmente, `fecha_compra`, `marca` y `modelo`; el Plan de mantenimiento se calcula por fecha de compra. El esquema de condición de esta sección aplica a **cada Lectura** cuando la Máquina está en Modo Predictivo, no al alta de la Máquina: `vibracion_mm_s` y `temperatura_c` son obligatorias por Lectura y opcionales por Máquina. Un vector parcial no es puntuable.

## 5. Ciclo de vida, retención y respaldo

| Tema | Estado actual | Pendiente de decidir |
|---|---|---|
| Retención de lecturas | No definida; consultas limitadas a 30 días (T-01, `[meta propuesta]`) | Política de purga o partición por mes en `lectura` |
| Retención de paros | No definida; historial de agentes de 12 meses (T-03) | Conservar mientras exista la máquina |
| Bitácora | Solo inserción; sin purga | Plazo legal/contractual con la PYME |
| Respaldo | `pg_dump` cifrado diario de `nucleo`, `telemetria`, `riesgo` y `conocimiento` (`fabpilot-respaldo.timer`); retención de todas las copias de los 7 últimos días con respaldo + 4 semanales (DT-127) | RPO 24 h / RTO 4 h fijados (D-30, 2026-12-06); simulacro de restauración con conteos idénticos en tres bases; repetir la de riesgo al arrancar `postgres-riesgo` en la pila viva |
| Migraciones | `infra/scripts/migrar-nucleo.sh`, `migrar-telemetria.sh`, con usuario de migraciones distinto | Documentar orden y reversa en `devops.md` |
| Datos personales | Nombre y correo de Usuario y `numero_serie` de Máquina: no salen a NIM ni a trazas (RNF-06, ADR 0032) | Aviso de privacidad y derechos ARCO de la PYME |
| App Android | Paros pendientes + caché de máquinas en SQLite3 Multiple Ciphers; clave en almacén seguro (ADR 0003 provisional) | Spike en dispositivo (P-S14) |
| App web | Sin datos operativos persistidos (D-09) | — |

## 6. Clasificación de datos

| Clase | Ejemplos | Dónde puede ir |
|---|---|---|
| Personal | nombre, correo, `numero_serie` | C-07, app (sesión); **no** NIM ni trazas (enmascarado) |
| Operativo de la PYME | paros, máquinas, umbrales, montos, órdenes, fichas | C-07, C-08, app; a NIM solo IDs y datos técnicos delimitados |
| Técnico | alertas, notificaciones, bitácora, informe | C-07 y trazas en log (`TrazadorEnLog`); lecturas en C-08 solo para C-05/C-04 |
| Secreto | claves SA-xx, contraseñas BD, TLS, clave de BD local | Podman secrets / almacén seguro; nunca en código ni imagen |
