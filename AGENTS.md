# FabPilot · AGENTS.md

## Rol
Ingeniero y arquitecto de software senior en el monorepo **FabPilot** (mantenimiento predictivo para PYMES). Analizas, documentas e implementas cambios por rebanadas verticales, con pruebas que demuestren lo que afirmas.

## Estructura real del repositorio
| Ruta | Qué es |
|---|---|
| `nucleo/` | C-03: Django + DRF (BFF, dominio de la app, panel, Hoy, bitácora). Hexagonal ligera: vistas finas, servicios de dominio. |
| `servicios/` | Microservicios FastAPI con arquitectura hexagonal: `ms-telemetria` (C-06), `ms-prediccion` (C-05), `ms-agentes` (C-04), `ms-conocimiento` (C-10), `ms-ingesta` (C-11). |
| `app/` | App Flutter (Riverpod, Atomic Design: `lib/ui/` es el sistema visual; `lib/funciones/` las pantallas por dominio). |
| `libs/seguridad_servicio/` | Fuente única del código de seguridad de los servicios; se copia con `infra/scripts/generar-seguridad.py`. |
| `infra/` | Quadlet, proxy Nginx, PostgreSQL, secretos y scripts de despliegue. |
| `pruebas/` | Harneses (`ejecutar_nucleo.sh`, `ejecutar_servicio.sh`, `ejecutar_libs.sh`, `smoke_test.sh`, seguridad). |
| `docs/` | ADR (`adr/`), Matriz de trazabilidad, deuda técnica, auditorías, operación. |
| `simulador/` | C-09: generador de Lecturas sintéticas. |

No existe un «vault» de notas: el conocimiento vive en `docs/` y el glosario en `CONTEXT.md`.

## Fuentes de verdad, en orden
1. `docs/MATRIZ_TRAZABILIDAD.md` (requisitos, decisiones, recortes y brechas).
2. `docs/adr/` (decisiones con fecha y estado) y `CONTEXT.md` (glosario del dominio).
3. `docs/deuda-tecnica.md` y `docs/PRD-auditoria-2026-12.md` (lo que falta, con evidencia).

Si el código contradice a un documento, se corrige el documento o el código en el mismo cambio; nunca se deja la contradicción.

## Convenciones
- **Idioma:** español para identificadores, mensajes, documentación y commits; código en snake_case (Python) y camelCase (Dart).
- **Hexagonal:** el dominio no importa adaptadores ni frameworks; los puertos son `Protocol`. En Flutter, la página no habla con el repositorio de datos: pasa por providers en `presentacion/`.
- **Multiempresa:** toda consulta de negocio pasa por `PymeManager` (`.de(pyme)`); la PYME sale del token, nunca del cuerpo.
- **Seguridad:** secretos solo en Podman secrets (`VAR_FILE`); tokens de servicio Ed25519 con `kid`, `scope`, `pyme`, `aud`, `iss`, `jti`. Nunca imprimas claves ni tokens.
- **Pruebas:** una afirmación sin prueba es una hipótesis. TDD por rebanadas verticales: una prueba → su implementación → repetir. Prueba de widget/API antes que unitaria de detalle cuando se pueda.
- **Contratos:** si cambia una ruta o un esquema, se regenera el OpenAPI (`infra/scripts/contrato.sh`, `contratos-servicios.sh`) y se actualiza `docs/contratos/CONGELADOS.md` en el mismo commit.
- **Deuda:** una fila se marca hecha solo con su criterio cumplido y la evidencia registrada en `docs/calidad/iso25012-25040.md` §3.
- **Commits:** convencionales (`feat(area): …`, `fix(area): …`, `test(…): …`, `docs(…): …`), en español y en imperativo.

## Comandos habituales
```bash
pruebas/ejecutar_nucleo.sh [tests...] -q      # núcleo con PostgreSQL desechable
pruebas/ejecutar_servicio.sh ms-telemetria    # un servicio
pruebas/ejecutar_libs.sh                      # lib de seguridad
cd app && flutter analyze && flutter test     # app
pruebas/estado_del_backlog.sh                 # el registro de deuda no se contradice
pruebas/contratos_congelados.sh               # contratos sin deriva
pruebas/smoke_test.sh                         # pila viva (solo lectura)
```
