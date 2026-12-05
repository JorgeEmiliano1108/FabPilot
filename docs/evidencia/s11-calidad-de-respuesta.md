# Evidencia de S11 · Calidad de respuesta

Fecha: 2026-12-05. ADR 0054. Issue 37.

## Funcionalidad

- **Re-ranking** determinista en C-10: prioriza coincidencia exacta, vigencia por `fecha_verificacion` y deprime duplicados por hash. Solo reordena fragmentos ya aprobados.
- **CAG selectivo** en C-03: precarga únicamente la Ficha aprobada de `(pyme, marca, modelo)` con `referencia F-<id>`, `hash` y texto; se invalida al cambiar `mantenimiento`. `CAG_HABILITADA=false` por defecto y sin tráfico extra.
- C-04 usa el contexto precargado en lugar de T-06, mantiene la referencia `F-` y rechaza citas fuera del conjunto recuperado.
- **Latencia real**: `ResultadoDeEjecucion.duracion_ms` se mide en `EjecutarDiagnostico`, viaja a C-03 y `latencia_p95_ms` se calcula desde `Diagnostico.duracion_ms`. Si no hay datos, es `null`; nunca se inventa.
- Dataset de evaluación con 6 casos (`M-`, `I-`, sin evidencia, negación de acciones) validable sin modelo real.

## Seguridad comprobada

| Prueba | Resultado |
|---|---|
| Re-ranking | No añade fragmentos no aprobados; duplicados por hash se deprimen |
| CAG | Hash cambia con la Ficha; flag apagado devuelve `None` |
| Citas | `F-12` sigue siendo verificable; `M-999` se rechaza |
| Latencia | p95 calculado de datos reales; sin datos → `null` |

## Ejecución

- Núcleo: `752 passed`.
- `ms-agentes`: `201 passed`, 1 skipped (NIM real); import-linter 4/4.
- `ms-conocimiento`: `13 passed`; `ms-ingesta`: `14 passed`.
- Flutter: `231 passed`, `flutter analyze` limpio (sin cambios de UI).
- Arquitectura, trazabilidad, contratos, generador, imágenes y SBOM: OK.
- E2E pgvector real: «todo en orden … páginas 14 y 15».
- Evaluador: «6 casos válidos (ejecución con modelo real queda HITL)».

## Límite

No se activó CAG en producción y no se ejecutó el dataset contra NIM/Qwen real. La mejora queda medida con los mismos mecanismos de S7: citas válidas, utilidad, corrección y ahora latencia p95.
