# Índice de documentación de FabPilot

Si dos documentos se contradicen, manda `MATRIZ_TRAZABILIDAD.md` (ADR-0041 fija la jerarquía por aspecto: alcance → Matriz §9.5; requisitos → Plan de desarrollo; UI → `DESIGN.md` y `tokens.dart`; narrativa → `docs/diseno/el-diseno-de-fab-v2.md`). Lo marcado **[objetivo]** describe diseño, no código existente.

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
| Auditoría histórica del 2026-11-10: qué se desarrolló, qué faltaba y qué necesitaba la UI (no describe el estado actual) | [10_11_2026_auditoría.md](10_11_2026_auditoría.md) | ISO/IEC 25010, WCAG 2.2, OWASP |
| Plan de la app (Atomic Design, rebanadas, seguridad y riesgos) | [PLAN_app.md](PLAN_app.md) | ADR 0022, `DESIGN.md` §5 |
| Plan de implementación del Sprint 5 a v0.2 (calendario, tareas, puerta de datos reales) | [PLAN_v0.2.md](PLAN_v0.2.md) | Matriz §4.3; `PLAN_v0.1.0.md` |
| Plan de entrega v0.1.0 (alcance reducido, entrega 2026-11-12) | [PLAN_v0.1.0.md](PLAN_v0.1.0.md) | Matriz §4.3 (regla de liberación) |
| Escaneo de seguridad del 2026-11-07 (Semgrep, gitleaks, Trivy) | [seguridad/escaneo-2026-11-07.md](seguridad/escaneo-2026-11-07.md) | OWASP A03, A06, A08 |
| Decisiones | [adr/](adr/) | ADR |
| Decisiones del alcance final (ADR 0028–0035: NIM, Borrador, fichas, AG-05, metadatos, panel, CRUD y Review) | [0028](adr/0028-nvidia-nim-como-e01.md), [0029](adr/0029-borrador-con-alerta-y-repuesto.md), [0030](adr/0030-fuentes-de-fichas-tecnicas.md), [0031](adr/0031-ag-05-conocimiento-de-maquina.md), [0032](adr/0032-metadatos-de-maquina-en-el-diagnostico.md), [0033](adr/0033-observabilidad-con-panel-de-componentes.md), [0034](adr/0034-crud-de-componentes-y-repuestos.md), [0035](adr/0035-sprint-review-y-no-verificables.md) | ADR |
| Decisiones de la ampliación para entrega (ADR 0036–0040: notificaciones, mantenimiento, alta de máquinas, nota técnica y Render) | [0036](adr/0036-notificaciones-en-app.md), [0037](adr/0037-mantenimiento-por-riesgo-y-fecha.md), [0038](adr/0038-alta-de-maquinas-por-administrador.md), [0039](adr/0039-nota-tecnica-en-informe.md), [0040](adr/0040-render-y-sembrador-de-demo.md) | Matriz §9.5 |
| Fuente única de verdad documental y nomenclatura de pantallas (ADR 0041) | [0041](adr/0041-fuente-unica-y-nomenclatura-de-pantallas.md) | Matriz §9.5; `DESIGN.md` §8 |
| Modo Básico: el producto funciona sin sensores (ADR 0062) | [0062](adr/0062-modo-basico-sin-sensores.md) | Matriz §3 (RF-03, RF-06), §7 y §9.3 |
| Diseño de Fab v2: narrativa, paleta reconciliada e inventario P-01…P-27 | [el-diseno-de-fab-v2.md](diseno/el-diseno-de-fab-v2.md) | ADR 0041 |
| Model card de C-05 (métricas y límites del modelo de riesgo) | [calidad/model-card.md](calidad/model-card.md) | RNF-ML-01/02 |
| Evidencia de entrega MVP (ampliacion 27-nov) | [seguridad/evidencia-mvp-entrega.md](seguridad/evidencia-mvp-entrega.md) | Matriz §9.5 |
| Sprint Review + Retrospective del 30-nov (alcance verificado y no verificables) | [sprint-review-2026-11-30.md](sprint-review-2026-11-30.md) | Matriz §9 |
| Contratos OpenAPI congelados en T0 | [contratos/CONGELADOS.md](contratos/CONGELADOS.md) | Matriz §9.4 |
| Glosario | `../CONTEXT.md` | — |

## Estado de la documentación frente al código (24-dic-2026)

Plan vigente: [PLAN_2026-12-24.md](PLAN_2026-12-24.md); los demás planes son históricos.

Fuente de verdad: `MATRIZ_TRAZABILIDAD.md` §3, §4, §9 y §9.5, `sprint-review-2026-11-30.md`, ADR 0028–0035 y ADR 0036–0040. La auditoría del 10-nov es histórica: no describe el estado actual. Para la entrega ante el asesor manda §9.5 y `seguridad/evidencia-mvp-entrega.md`.

- **Verificado:** autenticación, aislamiento por PYME y denegación por defecto; tokens de servicio Ed25519 con claves mínimas por contenedor (ADR 0006 v2).
- **Roles (ADR 0065 y 0068):** R-04 Técnico opera su PYME; R-05 Administrador de la aplicación cuida la plataforma y no pertenece a ninguna PYME. R-01 se retiró.
- **RF-06:** `ModeloRedNeuronal` versionado (`riesgo-v1`) con persistencia en `pg-riesgo`. Spearman 0.8673 y recall 0.875 (RNF-ML-01/02). Ver `calidad/model-card.md`.
- **Alerta interna:** C-05 la crea por el endpoint interno con SA-03. Desde el pivote del 2026-12-11 (ADR 0062), sin Lecturas no hay Puntaje de riesgo ni Alerta: el pipeline devuelve `None` y no escribe una fila «sana» en `pg-riesgo`.
- **Modo Básico (ADR 0062, 2026-12-11):** una Máquina con nombre y fecha de compra funciona sin sensores; el Plan nace de la fecha de compra con una tarea «Revisión general» (180 días por defecto) y el aviso corre por timer diario. El contrato de condición (`vibracion_mm_s`, `temperatura_c`) sigue siendo obligatorio para cada Lectura.
- **Agente:** T-01 a T-06 y AG-05 con catálogo semilla aprobado por una persona de la PYME (hoy R-04) (RF-15, ADR 0030/0031); bitácora de agente y bitácora técnica.
- **Borrador:** FK a `Alerta` y `Repuesto` y límite de monto por PYME (ADR 0029); una sola decisión humana por borrador.
- **Asistente de IA:** E-01 es NVIDIA NIM, API compatible con OpenAI, con fallback y API key en el Podman secret `nim_api_key` (ADR 0028).
- La alternativa autoalojada del ADR 0019 quedó descartada: D-32 no confirma GPU para un modelo local. La llamada real a NIM se verificó el 2026-11-23.
- **RNF-06:** se cumple con `TrazadorEnLog` y enmascarado previo; E-02 LangSmith es opcional y no se usa en producción (ADR 0028).
- **RF-20 a RF-23:** bitácora técnica, historial paginado, informe técnico Markdown y CRUD de `Componente`/`Repuesto` (ADR 0034); panel por PYME (ADR 0033).
- **Verificación:** recorrido E2E en backend (login → paro → alerta → borrador → aprobación → bitácora → informe) y contratos congelados (`contratos/CONGELADOS.md`).
- **App:** Flutter 3.47.4 / Dart 3.13.3. Inventario oficial P-01…P-27 (ADR-0041); implementados el acceso, máquinas, paros con cierre, alerta, borradores con confirmación, componentes, bitácora, historial, informe y campana; ver `seguridad/evidencia-mvp-entrega.md`.
- **Recortes vigentes (Matriz §9.5):** tablero O-01…O-04 (RF-25), RF-16 scraping, RNF-08 y push FCM. RF-12 se entrega como notificación in-app y RF-19 como mantenimiento sugerido. RF-13 se implementó en Ola 4 y RF-10 se reabrió como indicadores del tablero.
- También fuera: GPU. RPO 24 h / RTO 4 h quedaron fijados el 2026-12-06 con simulacro. En Render el proxy usa 443 gestionado por la plataforma; el 8443 local escucha solo en el propio equipo; el hotspot lo abre a propósito (ADR 0004). Cada recorte tiene dueño en la Matriz §9.3.
- La deuda técnica sigue en `deuda-tecnica.md`; el estado de los controles OWASP y su evidencia, en `seguridad/owasp.md`.
