# Flujo de datos, fronteras de confianza y modelo de amenazas

Complementa los diagramas de secuencia de `README.md` §5 (lectura → aprobación; paros). Controles y pruebas: `docs/MATRIZ_TRAZABILIDAD.md` §5 y §6. Clasificación de datos: `docs/arquitectura/datos.md` §6.

## 1. Diagrama de flujo de datos con fronteras de confianza

```mermaid
flowchart LR
  subgraph Z0["Zona no confiable"]
    U["Usuarios R-01…R-04 (app Android / web)"]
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
  subgraph Z4["Red salida (solo C-04)"]
    LLM["E-01 Proveedor LLM"]
    LS["E-02 LangSmith"]
  end
  U -- "1 JWT usuario · /api" --> PX --> DJ
  SIM -- "2 token dispositivo · /ingesta" --> PX --> TEL
  DJ -- "3 SQL (svc_django)" --> DB1
  TEL -- "4 SQL (svc_telemetria)" --> DB2
  PRE -- "5 GET lecturas (JWT SA-03)" --> TEL
  PRE -- "6 alerta (JWT SA-03)" --> DJ
  DJ -- "7 inicia diagnóstico (JWT SA-01)" --> AG
  AG -- "8 T-01 (SA-02)" --> TEL
  AG -- "9 T-02 (SA-02)" --> PRE
  AG -- "10 T-03/T-04/T-05 (SA-02)" --> DJ
  AG -- "11 solo IDs y datos técnicos" --> LLM
  AG -- "12 traza enmascarada" --> LS
```

Leyenda de datos por flecha: 1 credenciales, paros, decisiones (personal + operativo); 2 lecturas (técnico); 3 y 4 datos de cada dominio; 5 lecturas; 6 puntaje y umbral; 7 alerta y PYME; 8 a 10 datos de una sola máquina y PYME; 11 y 12 **sin nombres ni correos** (RNF-06, LLM02:2025).

## 2. Fronteras de confianza y qué cruza cada una

| Frontera | Quién cruza | Control en la frontera | Estado |
|---|---|---|---|
| Z0 → Z1 | App, dispositivos | TLS, límite 20 y 50 req/s, 404 a rutas no publicadas, `client_max_body_size 1m`, cabeceras seguras | Implementado (`infra/proxy/nginx.conf.tpl`); certificado autofirmado de desarrollo |
| Z1 → Z2 | Proxy | Solo `/api` e `/ingesta`; `/api/interno/` bloqueado | Implementado; P-S09 en `pruebas/seguridad/` |
| Dentro de Z2 | Servicio a servicio | JWT por cuenta con `scope` y `pyme`; lista de cuentas permitidas por endpoint | Implementado en los tres FastAPI; **sin TLS interno** (ADR 0006) |
| Z2 → Z3 | Servicios a su BD | Un solo dueño por BD, rol con SELECT/INSERT/UPDATE, red separada | Implementado (`infra/postgres/init-servicio.sh`) |
| Z2 → Z4 | Solo C-04 | Lista fija de hosts en el adaptador; sin ejecución de código | Riesgo aceptado: la red no filtra por dominio (ADR 0009) |
| Dentro de C-04 | Texto de usuario → LLM | Datos delimitados como datos; herramientas fijas; salida validada con Pydantic | P-S05, P-A01…A05 en `ms-agentes/tests` |

## 3. Modelo de amenazas (STRIDE) por activo

Alcance: MVP software-first. «Control» remite a la Matriz §5 (OWASP); «Residual» es lo que hoy no está cubierto.

| Activo / flujo | S · Suplantación | T · Manipulación | R · Repudio | I · Divulgación | D · Denegación | E · Elevación |
|---|---|---|---|---|---|---|
| Sesión de usuario (1) | Fuerza bruta → bloqueo tras 5 intentos, token 15 min (A07) | Token alterado → firma JWT (P-S01) | Bitácora solo inserción (A09) | TLS; token en almacén seguro (MASVS-STORAGE) | Límite de peticiones (API4) | Rol decidido por Django en cada petición (A01) |
| Lecturas (2) | Token por dispositivo; hash en BD (API2) | Esquema estricto, valores finitos, tiempo no futuro (A05) | Tabla `rechazo` | Token de otro dispositivo → 403 | Límite 50 req/s y 32 valores | Un dispositivo no lee ni escribe de otro (P-S04) |
| Llamadas entre servicios (5–10) | JWT firmado por cuenta (D-07) | HTTP sin cifrar en red `app` — **residual** | `sub` en cada llamada; bitácora de T-05 | Solo alcance y PYME del token | Topes de pasos, tiempo y tokens (RNF-07) | Denegar por defecto; T-05 solo crea borradores (LLM06) |
| Datos de otra PYME (3, 4) | — | Filtro `PymeManager` en cada consulta (P-S02) | — | 404 a recurso ajeno (BOLA) | — | Roles por acción (P-S10) |
| Diagnóstico por LLM (11) | — | Inyección de prompt en causa o repuesto (LLM01, P-S05) | Traza con ID en bitácora (RF-11) | Solo IDs y datos técnicos (LLM02) | Tope de tokens (LLM10) | Sin herramienta que apruebe, envíe o pague |
| BD local Android | — | Migración n→n+1 probada (P-U08) | — | SQLite cifrada; clave en almacén seguro (A04, P-S14 **sin ejecutar en dispositivo**) | — | — |
| Contenedores | — | Imagen alterada → digest fijado (A08) | — | Podman secrets, sin secretos en imagen (RNF-09) | Reinicio por systemd | Sin root, raíz de solo lectura, `cap-drop=ALL` (P-S12) |

## 4. Riesgos residuales (a decidir)

| # | Riesgo | Referencia | Propuesta |
|---|---|---|---|
| R-1 | Tráfico interno en HTTP | ADR 0006 | TLS/mTLS entre servicios tras el Sprint 0 |
| R-2 | Salida de C-04 sin filtro por destino | ADR 0009 | Proxy de salida con lista blanca después del MVP |
| R-3 | Admin de Django aumenta la superficie | ADR 0010 | Mantenerlo deshabilitado en producción |
| R-4 | Cifrado local no probado en dispositivo | ADR 0003, P-S14 | Spike en emulador/dispositivo |
| R-5 | Sin escaneo automático de dependencias, imágenes ni secretos | P-S11, P-S13 | Pipeline de CI (`devops.md` §5) |
| R-6 | Certificado TLS autofirmado y `--inseguro-dev` en el simulador | `infra/scripts/secretos.sh` | CA real y retirar la bandera fuera de desarrollo |
| R-7 | Sin ID de correlación entre servicios (README §7 lo exige) | — | Cabecera `X-Request-ID` en proxy y servicios |
