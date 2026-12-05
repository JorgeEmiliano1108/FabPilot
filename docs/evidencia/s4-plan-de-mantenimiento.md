# Evidencia de S4 · Plan de mantenimiento por Máquina

Fecha: 2026-12-05. ADR 0051. Issue `.scratch/multiagente-qwen3/issues/30-plan-de-mantenimiento-por-maquina.md`.

## Funcionalidad

- `GET /api/v1/maquinas/{id}/plan-de-mantenimiento/` para R-01 y R-04; R-05 y otra PYME quedan fuera.
- El módulo `mantenimiento.plan` combina `fecha_compra` (o último Paro planificado), intervalos de la Ficha aprobada y Nivel de riesgo (alto ×0.5, medio ×0.75, bajo ×1).
- Cada tarea lleva fecha sugerida o uno de: `sin_fecha_de_compra`, `sin_conocimiento_aprobado`, `sin_contador_de_horas`.
- Marca y modelo coinciden exactamente: no se reutiliza el plan de otro modelo.
- La fuente muestra `Manual VF-2 · p.14` y el Manual sigue siendo la única procedencia citada.
- Las notificaciones avisan 7 días antes o al vencimiento, una vez por tarea/fecha; sin Ficha se conserva el intervalo por defecto, etiquetado como tal.
- Las notificaciones exponen `contexto` seguro (`tipo`, `maquina_id`, `pagina`), nunca `referencia_id`.

## Seguridad comprobada

| Prueba | Resultado |
|---|---|
| R-05 / otra PYME | 403 / 404 |
| Ficha de otro modelo | `sin_conocimiento_aprobado` |
| Sin fecha de compra | Sin fecha inventada |
| Tarea por horas sin horómetro | Estado explícito, sin fecha falsa |
| Denegación de ruta | `plan-de-mantenimiento/` en la matriz |
| Pantalla | Sin botones de aprobar ni pagar (AUD-12) |

## Ejecución

- Núcleo: `701 passed`.
- Flutter: `225 passed`, `flutter analyze` sin issues.
- Dispositivo `ZY22FWT7TP`: AUD-01…04, AUD-11 y AUD-12 → **6/6 en verde**.
- Arquitectura, trazabilidad (34 requisitos), contratos congelados y `generar-seguridad.py --comprobar` (23 archivos): OK.

## Límite

Sigue siendo Mantenimiento sugerido determinista, no probabilidad de falla. Sin Manual aprobado se usa el intervalo por defecto y se dice explícitamente.
