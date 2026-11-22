# Datos: modelo, diccionario, entradas y ciclo de vida

Fuente de verdad del esquema: `nucleo/aplicaciones/*/models.py` (C-07) y `servicios/ms-telemetria/src/ms_telemetria/adaptadores/salida/tablas.py` (C-08, migración `migraciones/versiones/0001_inicial.py`). Si este documento y el código difieren, manda el código y se corrige el documento. Vocabulario: `CONTEXT.md`. Requisitos: `docs/MATRIZ_TRAZABILIDAD.md`.

**Estado del esquema.** Implementado hoy: PYME, Usuario, Máquina, Paro, Entrada de bitácora (con `referencia` y `request_id`, D-26/S-04), Borrador y Aprobación (`ordenes_borrador`, `ordenes_aprobacion`, S3), Intento de acceso (`cuentas_intento_acceso`, PL-08) y la lista negra de tokens (`token_blacklist_*`, PL-09) (C-07) y Dispositivo, Lectura, Rechazo (C-08). **Aún sin modelo:** Repuesto, Alerta, Diagnóstico, Notificación (apps `notificaciones` y `tablero` vacías). `Borrador` no tiene claves foráneas a Alerta ni a Repuesto hasta v0.2 (D-24). Se muestran como *planificado* según README §6.

## 1. Bases de datos y propietarios

| Base | Componente | Único que se conecta | Esquema | Roles de BD |
|---|---|---|---|---|
| `nucleo` (C-07) | PostgreSQL 18 | C-03 Django (`svc_django`) | `nucleo` | `svc_django`: SELECT/INSERT/UPDATE · `migraciones_nucleo`: dueño, solo para migrar |
| `telemetria` (C-08) | PostgreSQL 18 | C-06 ms-telemetría | `telemetria` | análogo (`infra/postgres/init-servicio.sh`) |

C-05 ms-predicción **no tiene base**: guarda el último puntaje en memoria (`AlmacenEnMemoria`); se pierde al reiniciar (DT-19).

## 2. Diagrama entidad-relación

```mermaid
erDiagram
  PYME ||--o{ USUARIO : "tiene (excepto R-05)"
  PYME ||--o{ MAQUINA : posee
  PYME ||--o{ PARO : "aísla por PYME"
  PYME ||--o{ BITACORA_ENTRADA : "aísla por PYME"
  MAQUINA ||--o{ PARO : "se detiene en"
  USUARIO ||--o{ PARO : registra
  USUARIO |o--o{ BITACORA_ENTRADA : "actúa (persona)"
  MAQUINA ||--o{ ALERTA : "genera [planificado]"
  ALERTA ||--o| DIAGNOSTICO : "tiene [planificado]"
  ALERTA ||--o| ORDEN_BORRADOR : "origina [planificado]"
  REPUESTO ||--o{ ORDEN_BORRADOR : "se propone en [planificado]"
  ORDEN_BORRADOR ||--o{ APROBACION : "decide [planificado]"
```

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
| | rol | varchar(4) | R-01…R-05 | §6.1 Matriz |
| | pyme | FK nula | `CHECK`: R-05 sin PYME; los demás con PYME | RF-02 |
| `activos_maquina` | umbral | decimal(3,2) | `CHECK` 0 ≤ umbral ≤ 1 | RF-03 |
| | (pyme, nombre) | único | nombre único por PYME | RF-03 |
| `paros_paro` | inicio / fin | timestamptz | `CHECK` fin nulo o fin > inicio; fin nulo = abierto | RF-05 |
| | tipo | varchar(14) | `planificado` \| `no_planificado` | RF-05 |
| | causa | varchar(200) | obligatoria; texto no confiable para agentes | RF-05, LLM01 |
| | uuid_cliente | uuid | único: idempotencia de la sincronización | RF-13 |
| | captured_at / received_at | timestamptz | el downtime usa `captured_at` | RF-13 |
| `bitacora_entrada` | actor_tipo, usuario, cuenta_servicio, accion, traza_id, request_id, creado | | solo inserción (`save` y `delete` lanzan `InmutableError`; P-S08 lo verifica en BD); `request_id` correlaciona con el `X-Request-ID` de la petición y tiene valor por defecto en la base para que el código anterior pueda insertar durante el despliegue | RF-11 |
| `dispositivo` | token_hash | varchar(64) | solo el hash del token; único | RF-04 |
| `lectura` | valores | jsonb | de 1 a 32 pares `nombre→número finito`; nombre `^[a-z][a-z0-9_]{0,39}$` | RF-04 |
| `rechazo` | motivo | text | todo 422/403 se registra | RF-04 |

Aislamiento: cada tabla de negocio lleva `pyme`; el acceso pasa por `PymeManager` (`nucleo/nucleo_comun/pyme.py`). Ver P-S02.

## 4. Entradas de datos (inputs)

| Entrada | Origen | Canal | Validación en el borde | Rechazo |
|---|---|---|---|---|
| Lectura de condición | Simulador C-09, CSV, dispositivo | `POST /ingesta` → ms-telemetría `/v1/ingesta/lecturas` | `LecturaEntrante` (Pydantic, `extra="forbid"`): id de dispositivo, marca con zona horaria y no futura (+5 min), 1–32 valores finitos | 422 + registro en `rechazo`; token de otro dispositivo → 403 |
| Paro (en línea) | App | `/api` → Django | Serializador; `CHECK` de BD | 400 |
| Paro (sin conexión, Android) | App, base local cifrada | `POST /api/v1/paros/sincronizar/` | UUID, rol R-04, filtro PYME. **El servidor aún responde 501** (HU-13) | pendiente |
| Credenciales | App | `/api/v1/auth/token/` | simplejwt (ADR 0008) | 401; bloqueo tras 5 intentos |
| Catálogo, umbrales, máquinas | R-01 | Admin de Django (ADR 0010, deshabilitado por defecto) | Validadores del modelo | — |
| Texto libre (causa del paro, nombre de repuesto) | Personas | — | Tratado como dato no confiable para el LLM | P-S05 |

**Simulador (C-09).** `simulador/src/simulador/generador.py` produce lecturas con semilla fija (`vibracion_mm_s` y `temperatura_c`, media/desviación supuestas) y una rampa lineal de degradación hasta `FALLA` para forzar alertas; `leer_csv` carga un CSV con columna `marca_de_tiempo` (ISO 8601 con zona horaria) y una columna numérica por variable. Envía con el token de su dispositivo; `--inseguro-dev` acepta el certificado autofirmado y solo debe usarse en desarrollo. Los datos son sintéticos y no estiman el efecto en una planta.

**Esquema de condición.** La lista de variables de condición permitidas **no está definida en las fuentes** (supuesto `MAX_VALORES = 32`). Falta fijar unidades y rangos por tipo de máquina (deuda D-T4).

## 5. Ciclo de vida, retención y respaldo

| Tema | Estado actual | Pendiente de decidir |
|---|---|---|
| Retención de lecturas | No definida; consultas limitadas a 30 días (T-01, `[meta propuesta]`) | Política de purga o partición por mes en `lectura` |
| Retención de paros | No definida; historial de agentes de 12 meses (T-03) | Conservar mientras exista la máquina |
| Bitácora | Solo inserción; sin purga | Plazo legal/contractual con la PYME |
| Respaldo | Volúmenes `pg-nucleo` y `pg-telemetria` (Quadlet); sin respaldo automático | `pg_dump` programado y prueba de restauración |
| Migraciones | `infra/scripts/migrar-nucleo.sh`, `migrar-telemetria.sh`, con usuario de migraciones distinto | Documentar orden y reversa en `devops.md` |
| Datos personales | Nombre y correo de Usuario; no salen a LLM ni LangSmith (RNF-06) | Aviso de privacidad y derechos ARCO de la PYME |
| App Android | Paros pendientes + caché de máquinas en SQLite3 Multiple Ciphers; clave en almacén seguro (ADR 0003 provisional) | Spike en dispositivo (P-S14) |
| App web | Sin datos operativos persistidos (D-09) | — |

## 6. Clasificación de datos

| Clase | Ejemplos | Dónde puede ir |
|---|---|---|
| Personal | nombre, correo | C-07, app (sesión); **no** LLM ni LangSmith |
| Operativo de la PYME | paros, máquinas, umbrales, montos, órdenes | C-07, C-08, app; al LLM solo IDs y datos técnicos |
| Técnico | lecturas, puntajes | C-08, C-05 en memoria, trazas |
| Secreto | claves SA-xx, contraseñas BD, TLS, clave de BD local | Podman secrets / almacén seguro; nunca en código ni imagen |
