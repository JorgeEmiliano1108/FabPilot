# Índice de documentación de FabPilot

Si dos documentos se contradicen, manda `MATRIZ_TRAZABILIDAD.md`. Lo marcado **[objetivo]** describe diseño, no código existente.

| Tema | Documento | Normas / marcos |
|---|---|---|
| Requisitos, trazabilidad, decisiones, brechas | [MATRIZ_TRAZABILIDAD.md](MATRIZ_TRAZABILIDAD.md) | ISO/IEC 25010 (§4), OWASP (§5) |
| Contexto y contenedores (C4) | [arquitectura/c4.md](arquitectura/c4.md) | — |
| Frontend (Flutter) | [arquitectura/frontend.md](arquitectura/frontend.md) | OWASP MASVS |
| Backend y microservicios | `../README.md` §4, ADR 0001, 0006–0016 | Arquitectura hexagonal |
| APIs | [arquitectura/apis.md](arquitectura/apis.md), [contratos/](contratos/) | OWASP API Top 10:2023 |
| Base de datos y datos de entrada | [arquitectura/datos.md](arquitectura/datos.md) | ISO/IEC 25012 |
| Flujo de datos y amenazas | [arquitectura/flujo-de-datos.md](arquitectura/flujo-de-datos.md) | STRIDE |
| UI/UX | `../DESIGN.md` | WCAG 2.2 AA |
| Seguridad por diseño | [arquitectura/seguridad-por-diseno.md](arquitectura/seguridad-por-diseno.md) | Secure by design |
| OWASP | [seguridad/owasp.md](seguridad/owasp.md) | Top 10:2025, API 2023, LLM 2025, MASVS |
| Calidad | [calidad/iso25010.md](calidad/iso25010.md), [calidad/iso25012-25040.md](calidad/iso25012-25040.md) | ISO/IEC 25010, 25012, 25040 |
| DevOps | [arquitectura/devops.md](arquitectura/devops.md), `../.github/workflows/ci.yml` | — |
| Deuda técnica | [deuda-tecnica.md](deuda-tecnica.md) | ISO/IEC 25010, OWASP |
| Auditoría del 2026-11-10: qué se desarrolló, qué falta para el MVP y qué necesita la UI (RF, RNF, roles, pantallas, API real) | [10_11_2026_auditoría.md](10_11_2026_auditoría.md) | ISO/IEC 25010, WCAG 2.2, OWASP |
| Plan de la app (Atomic Design, rebanadas, seguridad y riesgos) | [PLAN_app.md](PLAN_app.md) | ADR 0022, `DESIGN.md` §5 |
| Plan de implementación del Sprint 5 a v0.2 (calendario, tareas, puerta de datos reales) | [PLAN_v0.2.md](PLAN_v0.2.md) | Matriz §4.3; `PLAN_v0.1.0.md` |
| Plan de entrega v0.1.0 (alcance reducido, entrega 2026-11-12) | [PLAN_v0.1.0.md](PLAN_v0.1.0.md) | Matriz §4.3 (regla de liberación) |
| Escaneo de seguridad del 2026-11-07 (Semgrep, gitleaks, Trivy) | [seguridad/escaneo-2026-11-07.md](seguridad/escaneo-2026-11-07.md) | OWASP A03, A06, A08 |
| Decisiones | [adr/](adr/) | ADR |
| Glosario | `../CONTEXT.md` | — |

## Estado de la documentación frente al código (2026-11-22)

- **Implementado y verificado:** autenticación con bloqueo por cuenta+IP, límite de ritmo, rotación de refresh y cierre de sesión (ADR 0008; DT-04/56/57); tokens Ed25519 y claves mínimas por contenedor (ADR 0006 v2; DT-45/62/63); máquinas e ingesta con `uuid_cliente` idempotente (DT-68); riesgo placeholder y grafo con medida de tokens previa al modelo (DT-24/44/60/61); adaptadores de memoria solo con `MODO=desarrollo` (DT-29); bitácora con escritura de agentes y aprobaciones en la misma transacción (DT-49); registro de eventos de seguridad sin PII (DT-54); matriz de permisos completa (DT-36); alertas, sincronización en servidor (201), órdenes, notificaciones y tablero en demo (routers en `config/urls.py`); lista fija de hosts de C-04 y `borde` aislado (DT-46/47); imagen final sin `pip` y sin `tests/` (DT-18/69).
- **App:** 8 pantallas con atomic-design completo — átomos, moléculas, 14 organismos y plantillas — con accesibilidad y goldens probados (ADR 0022, DT-43); base local cifrada y sincronizador probados en widget, **sin ejecutar en dispositivo** (DT-34/35 siguen parciales).
- **Parcial:** TLS interno en la red `app` (D-35; mitigación de red en DT-08/57); cobertura y `mypy` requieren dependencias nuevas (DT-03); Ola 3 del modelo real, diferida por D-05/D-32 (DT-19/23/70).
- **Pila viva:** `p_s09_puertos.sh`, `p_s12_contenedores.sh`, `aislamiento_bd.sh`, `claves_de_servicio.sh`, `falsificacion_jwt.sh` y ZAP/Locust no corren en CI; requieren el despliegue real. Ver `operacion/decisiones-pendientes.md`.
- Las auditorías de 2026-11-04, 11-08 y 11-22 están registradas en `deuda-tecnica.md` y sus cierres medidos en `calidad/iso25012-25040.md` §3. El estado de los controles OWASP está en `seguridad/owasp.md`.
- `nucleo/tests/test_alertas_internas.py` corre sin marcas `xfail` desde que se cerró DT-16; hoy la suite del núcleo no tiene `xfail`.
