# Auditoría de la app en dispositivo — 30-nov-2026

**Alcance.** Funcionalidad, distribución UX/UI, seguridad y logs de todo lo desarrollado hasta el slice «Ficha de modelo aprobada». Ejecutado con el teléfono conectado (`moto g52`, `ZY22FWT7TP`, Android 13, 1080×2400).

## Método (`skills-main/`)

| Skill | Uso en la auditoría |
|---|---|
| `diagnose` | Acción en pantalla → verificación por API → captura y `logcat`. |
| `tdd` | Cada comprobación se escribió primero como prueba y luego se corrigió el dato de prueba. |
| `grill-with-docs` | Vocabulario de `CONTEXT.md` y jerarquía de ADR: en pantalla «Asistente de IA», no «agente». |
| `zoom-out` | Se cotejó cada dato visible en su frontera: app → C-02 → C-03 → C-04. |
| `triage` | Hallazgos con etiquetas de `docs/agents/triage-labels.md`. |

## Orquestación

```bash
DB_PASSWORD=... FABPILOT_CORREO=admin@demo.fabpilot.mx FABPILOT_CLAVE=... \
  bash pruebas/auditoria/app_auditoria.sh
```

Evidencia cruda: `/tmp/opencode/auditoria/20261130-231534/` (integración, `logcat`, capturas y logs de las suites).

## Resultados

| Capa | Prueba | Resultado |
|---|---|---|
| App en teléfono, datos controlados | `integration_test/app_auditoria_test.dart` (4 casos) | **4/4 OK** |
| App contra Render, R-01 | `ui_telefono.sh --instalar` + `/api/v1/salud` | **HTTP 200**, acceso correcto, 5 destinos legibles |
| App contra Render, R-04 | `ui_telefono.sh` | **3 destinos**; `/borradores/` y `/bitacora/` responden **403** |
| C-03 | `pytest -q` | **600 passed** |
| C-04 | `pytest -q` | **178 passed, 1 skipped** (opt-in NIM real) |
| Flutter | `flutter test` | **214 passed** |
| Arquitectura | `import-linter` | **4 contratos kept** |
| Contratos | OpenAPI congelados | **sin deriva** |
| Logs | `adb logcat` filtrado | sin `flutter`/`fabpilot` exceptions, sin 401/403/429 inesperados |

### Casos de la app en el teléfono

| ID | Comprobación | Resultado |
|---|---|---|
| AUD-01 | R-01 ve alerta con nombre de Máquina, Diagnóstico, Evidencia `L-20481`/`P-318`/`F-12`, ficha con uso previsto, `2026-11-10` y «No calculable sin horómetro»; **no muestra** `SER-SECRETO`, `numero_serie`, `Bearer` ni `token` | OK |
| AUD-02 | R-01 navega a Borradores y ve el pendiente | OK |
| AUD-03 | R-04 no entra a Borradores, ve la ficha en modo solo lectura y no ve «Aprobar» | OK |
| AUD-04 | Sin jerga de agente en pantalla; texto fijo «Revisado por el Administrador · Fuente citada» | OK |

## Hallazgos

| Id | Etiqueta | Severidad | Hallazgo | Estado |
|---|---|---|---|---|
| AUD-FIX-01 | `needs-triage` | Baja | La prueba AUD-01 falló porque el dato falso traía `proxima: ''` en un intervalo por horas; el contrato real envía «No calculable sin horómetro». La app mostraba «Sin dato» ante ese valor vacío. Se corrigió el dato de prueba para reflejar el contrato. | **Cerrado** |
| LOG-01 | `needs-triage` | Baja | La app no emite logs propios etiquetados; `logcat` solo muestra ruido del sistema. La correlación se verificó por estado de API y por aserciones de UI, no por ID de petición. | Abierta |
| DEP-01 | `needs-triage` | Baja | LangSmith 0.14.14 emite 13 `DeprecationWarning` de `asyncio.iscoroutinefunction` en Python 3.14; no afecta la ejecución. | Abierta |
| UX-01 | `ready-for-human` | — | Barra inferior con 5 destinos para R-01 y 3 para R-04, etiquetas completas y sin truncamiento a 1080 px (antes «Máquina s», «Borrador es»). | **Cerrado** |
| SEC-01 | `ready-for-human` | — | R-04 recibe 403 en `/borradores/` y `/bitacora/`; la app no ofrece esas acciones. Sin dato sensible en pantalla. | **Cerrado** |

## Evidencia visual

- `docs/evidencia/ui-render-2026-11-30/` — corrida anterior con el despliegue.
- `/tmp/opencode/ui-render/evidencia-20261130-231356/02_despues_de_acceso.png` — R-01, 5 destinos.
- `/tmp/opencode/ui-render/evidencia-20261130-231447/02_despues_de_acceso.png` — R-04, 3 destinos.
- `/tmp/opencode/auditoria/20261130-231534/integracion.log` — 4/4 casos en dispositivo.

## Conclusión

La app desarrollada funciona en el dispositivo, respeta el lenguaje del glosario, no expone datos sensibles y mantiene el privilegio mínimo por rol. No hay fallos funcionales ni de seguridad en el slice auditado. Los dos únicos hallazgos abiertos son de observabilidad y dependencias, ninguno bloqueante.
