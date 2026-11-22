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

## Estado de la documentación frente al código (2026-11-08)

- Documentado y también implementado: autenticación de usuarios con bloqueo por intentos, límite de ritmo, rotación de refresh y cierre de sesión (ADR 0008); tokens de servicio con Ed25519 y claves mínimas por contenedor (ADR 0006 v2); máquinas; ingesta de lecturas; riesgo placeholder; grafo de agentes con modelo simulado; adaptadores de memoria solo con `MODO=desarrollo`; imágenes de Python sin `pip`; base local cifrada y sincronizador de la app (sin ejecutar en dispositivo).
- **Parcial:** bitácora (solo inserción y escritor único `registrar_evento` para decisiones e importación, con correlación y sin PII; los agentes aún no escriben, DT-49); registro de eventos de seguridad (ausente, DT-54); permisos por rol (2 de 11 acciones probadas, DT-36).
- Documentado como **[objetivo]**: alertas (HU-05), sincronización en servidor (HU-13, responde 501), órdenes y aprobaciones, notificaciones, tablero, lista de hosts permitidos de C-04 (DT-47), salida a internet solo de C-04 (hoy `borde` también, DT-46), pantallas de la app (esqueletos).
- Las dos auditorías (2026-11-04 y 2026-11-08) están registradas como DT-45 a DT-74 en `deuda-tecnica.md`. El estado de los controles OWASP, con su evidencia, está en `seguridad/owasp.md`.
- `nucleo/tests/test_alertas_internas.py` importa `aplicaciones.alertas`, que no existe (DT-02, DT-16). Sus pruebas están marcadas `xfail(strict=True)`: la suite del núcleo se recolecta completa y la prueba pasa a fallo en cuanto exista la app.
