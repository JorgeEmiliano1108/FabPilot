# Flujo de datos, fronteras de confianza y modelo de amenazas

Complementa los diagramas de secuencia de `README.md` §5 (lectura → aprobación; paros). Controles y pruebas: `docs/MATRIZ_TRAZABILIDAD.md` §5 y §6. Clasificación de datos: `docs/arquitectura/datos.md` §6.

## 1. Diagrama de flujo de datos con fronteras de confianza

```mermaid
flowchart LR
  subgraph Z0["Zona no confiable"]
    U["Usuarios R-01 Administrador y R-04 Técnico (app Android / web)"]
    SIM["Simulador, CSV, dispositivo (token propio)"]
  end
  subgraph Z1["Borde (red borde)"]
    PX["C-02 Proxy · TLS 1.2/1.3 · límite de peticiones · /api/interno → 404"]
  end
  subgraph Z2["Red app (HTTP interno, JWT de servicio)"]
    DJ["C-03 Django"]
    TEL["C-06 ms-telemetría"]
    PRE["C-05 ms-predicción"]
    AG["C-04 ms-agentes"]
  end
  subgraph Z3["Redes de datos (una por BD)"]
    DB1[("C-07 PostgreSQL núcleo")]
    DB2[("C-08 PostgreSQL telemetría")]
  end
  subgraph Z4["Red salida (solo C-04, allowlist en código)"]
    NIM["E-01 NVIDIA NIM · con fallback"]
    TRZ["TrazadorEnLog (RNF-06)"]
  end
  U -- "1 JWT usuario · /api" --> PX --> DJ
  SIM -- "2 token dispositivo · /ingesta" --> PX --> TEL
  DJ -- "3 SQL (svc_django)" --> DB1
  TEL -- "4 SQL (svc_telemetria)" --> DB2
  PRE -- "5 GET lecturas (JWT SA-03)" --> TEL
  PRE -- "6 alerta (JWT SA-03)" --> DJ
  DJ -- "7 inicia diagnóstico (JWT SA-01)" --> AG
  DJ -- "7b última lectura (JWT SA-01)" --> TEL
  DJ -- "7c frescura: último puntaje (JWT SA-02)" --> PRE
  AG -- "8 T-01 (SA-02)" --> TEL
  AG -- "9 T-02 (SA-02)" --> PRE
  AG -- "10 T-03/T-04/T-05/T-06 (SA-02)" --> DJ
  AG -- "11 solo IDs y datos técnicos" --> NIM
  AG -- "12 traza enmascarada" --> TRZ
```

Leyenda de datos por flecha: 1 credenciales, paros, decisiones (personal + operativo); 2 lecturas (técnico); 3 y 4 datos de cada dominio; 5 lecturas; 6 puntaje y umbral (persistidos en `pg-riesgo`, ADR 0055); 7 alerta y PYME; 8 a 10 datos de una sola máquina y PYME; 11 y 12 **sin nombres, correos ni `numero_serie`** (RNF-06, ADR 0032, LLM02:2025).

El disparo de la flecha 6 en producción lo hace `infra/quadlet/ms-prediccion.timer` cada 15 minutos contra `POST /v1/lote` (ADR 0014/0055); el sembrador `infra/scripts/sembrar-demo.sh` solo prepara la demo (ADR 0040). C-03 entrega las máquinas y sus umbrales por `GET /api/interno/v1/maquinas/` con SA-03. Tras crear la alerta, C-05 solicita el diagnóstico a C-04 con SA-01; si C-04 no responde, el lote continúa y queda evento de seguridad sin token.

**7b y 7c · frescura (ND-04, rebanada 09).** `verificar-frescura.timer` corre cada 15 minutos, cinco minutos después del lote. C-03 pide a C-06 la última Lectura por Máquina (SA-01) y a C-05 el último Puntaje (SA-02); si una Máquina con Lecturas recientes tiene un Puntaje de más de 30 minutos, o tiene Lecturas y ningún Puntaje, escribe un `EventoDeComponente` de aviso que el panel del Vigilante ya muestra y el comando sale con código 1. No se consulta `/salud`: un servicio que responde pero no evalúa no demuestra frescura. Detalle y runbook: `docs/operacion/frescura-del-pipeline.md`.

## 2. Fronteras de confianza y qué cruza cada una

| Frontera | Quién cruza | Control en la frontera | Estado |
|---|---|---|---|
| Z0 → Z1 | App, dispositivos | TLS, límite 20 y 50 req/s, 404 a rutas no publicadas, `client_max_body_size 1m`, cabeceras de seguridad (HSTS, CSP, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `nosniff`, `no-store`) | Implementado y probado en el proxy real (`pruebas/seguridad/cabeceras_del_proxy.sh`, DT-06); certificado autofirmado de desarrollo; puerto publicado **8443 documentado**, objetivo 443 fuera de alcance (D-19/DT-48, Matriz §9.2) |
| Z1 → Z2 | Proxy | Solo `/api` e `/ingesta`; `/api/interno/` bloqueado | Implementado; que `/api/interno/` dé 404, incluso con rutas disfrazadas, lo prueba `cabeceras_del_proxy.sh`; P-S09 (`p_s09_puertos.sh`) solo escanea puertos |
| Dentro de Z2 | Servicio a servicio | JWT Ed25519 por cuenta con `kid`, `scope` y `pyme`; lista de cuentas permitidas por endpoint; cada contenedor monta solo sus claves (ADR 0006 v2) | Implementado en los tres FastAPI y en el núcleo (falta aplicarlo a la pila en marcha, DT-45); **sin TLS interno** (DT-08) |
| Z2 → Z3 | Servicios a su BD | Un solo dueño por BD, rol con SELECT/INSERT/UPDATE, red separada | Implementado (`infra/postgres/init-servicio.sh`) |
| Z2 → Z4 | Solo C-04 | E-01 es NVIDIA NIM: allowlist `integrate.api.nvidia.com` en el adaptador, fallback y API key en Podman secret (ADR 0028). Sin ejecución de código | Riesgo aceptado: la red `salida` no filtra por dominio y `borde` tampoco bloquea la salida del proxy y del simulador (ADR 0009, DT-46), fuera de alcance del 30-nov |
| Dentro de C-04 | Texto de usuario → LLM | Datos delimitados como datos; herramientas fijas; salida validada con Pydantic | P-S05, P-A01…A05 en `ms-agentes/tests` |

## 3. Modelo de amenazas (STRIDE) por activo

Alcance: MVP software-first. «Control» remite a la Matriz §5 (OWASP); «Residual» es lo que hoy no está cubierto.

| Activo / flujo | S · Suplantación | T · Manipulación | R · Repudio | I · Divulgación | D · Denegación | E · Elevación |
|---|---|---|---|---|---|---|
| Sesión de usuario (1) | Fuerza bruta → bloqueo tras 5 intentos y límite de ritmo, token 15 min, refresh rotatorio con lista negra (A07; ADR 0008) | Token alterado → firma JWT (P-S01) | Bitácora de solo inserción: escriben las decisiones de borrador (R-01), T-05 y el Técnico (RF-20) | TLS; token en almacén seguro (MASVS-STORAGE) | Límite de peticiones (API4) | Rol decidido por Django en cada petición (A01): R-01 y R-04 |
| Lecturas (2) | Token por dispositivo; hash en BD (API2) | Esquema estricto, valores finitos, tiempo no futuro (A05) | Tabla `rechazo` | Token de otro dispositivo → 403 | Límite 50 req/s y 32 valores | Un dispositivo no lee ni escribe de otro (P-S04) |
| Llamadas entre servicios (5–10) | JWT Ed25519 por cuenta con `kid` (ADR 0006 v2) | HTTP sin cifrar en red `app` — **residual** | `sub` en cada llamada; T-05 escribe la bitácora de agente con `traza_id` (ADR 0029) | Solo alcance y PYME del token | Topes de pasos, tiempo y tokens (RNF-07) | Denegar por defecto; T-05 solo crea borradores (LLM06) |
| Datos de otra PYME (3, 4) | — | Filtro `PymeManager` en cada consulta (P-S02) | — | 404 a recurso ajeno (BOLA) | — | Roles por acción (P-S10) |
| Diagnóstico por NIM (11) | — | Inyección de prompt en causa o repuesto (LLM01, P-S05) | ID de traza en el Diagnóstico y en la bitácora de agente; RNF-06 usa `TrazadorEnLog` (LangSmith opcional) | Solo IDs y datos técnicos; enmascarado de nombres, correos y `numero_serie` (LLM02, ADR 0032) | Tope de tokens (LLM10) | Sin herramienta que apruebe, envíe o pague (T-01 a T-06) |
| BD local Android | — | Migración n→n+1 probada (P-U08) | — | SQLite cifrada; clave en almacén seguro (A04, P-S14 **sin ejecutar en dispositivo**) | — | — |
| Contenedores | — | Imagen alterada → digest fijado en las imágenes base, **no** en las propias (A08, DT-09) | — | Podman secrets, sin secretos en imagen (RNF-09) | Reinicio por systemd | Sin root, raíz de solo lectura, `cap-drop=ALL` (P-S12) |

## 4. Riesgos residuales (a decidir)

| # | Riesgo | Referencia | Propuesta |
|---|---|---|---|
| R-1 | Tráfico interno en HTTP | ADR 0006 | TLS/mTLS entre servicios tras el Sprint 0 |
| R-2 | Red `salida` sin filtro por destino (la allowlist en código ya existe, ADR 0028) | ADR 0009/0028 | Proxy de salida con lista blanca; fuera del alcance del 30-nov |
| R-3 | Admin de Django aumenta la superficie | ADR 0010 | Mantenerlo deshabilitado en producción |
| R-4 | Cifrado local no probado en dispositivo | ADR 0003, P-S14 | Spike en emulador/dispositivo |
| R-5 | Sin escaneo automático de dependencias, imágenes ni secretos | P-S11, P-S13 | Pipeline de CI (`devops.md` §5) |
| R-6 | Certificado TLS autofirmado y `--inseguro-dev` en el simulador | `infra/scripts/secretos.sh` | CA real y retirar la bandera fuera de desarrollo |
| R-7 | Sin ID de correlación entre servicios (README §7 lo exige) | — | Cabecera `X-Request-ID` en proxy y servicios |
| R-8 | RF-13 (sincronización offline) implementada en la Ola 4 | Matriz §3.3, WP-08 | Verificada con `tests/test_sincronizacion_de_paros.py` (8 pruebas) y P-I05 |
