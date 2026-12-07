# Evidencia de S7 · Feedback y métricas de calidad

Fecha: 2026-12-05. ADR 0047. Issue `.scratch/multiagente-qwen3/issues/33-feedback-y-metricas-de-calidad.md`.

## Funcionalidad

- `POST /api/v1/feedback/` guarda una opinión por persona y contexto: utilidad del Diagnóstico (R-01/R-04) y corrección del Repuesto (solo R-01).
- La nota se enmascara antes de guardarse: correos, teléfonos, nombres registrados y secuencias de dos o tres palabras con mayúscula inicial.
- `GET /api/v1/metricas/calidad/` agrega, solo para R-01, totales de Diagnóstico, porcentaje con cita válida, utilidad, corrección del Repuesto y latencia p95 (explícitamente `null` hasta instrumentarla).
- `python manage.py exportar_dataset_calidad` escribe JSONL anonimizado con IDs hasheados; apto para dev/CI, nunca para producción.
- La app muestra «¿Te sirvió el diagnóstico?» en P-10 y «¿Era correcto el repuesto?» en Borradores aprobados, con dos respuestas equilibradas y confirmación visible.

## Seguridad comprobada

| Prueba | Resultado |
|---|---|
| R-04 opinando del Repuesto | 403 |
| Otra PYME | 404 |
| Segunda opinión de la misma persona | 409 |
| Nota con nombre/correo/teléfono | Enmascarada |
| Export con datos semilla | Sin PYME, correos ni nombres |
| R-04/R-05 en métricas | 403 |
| Denegación de rutas | `/feedback/` y `/metricas/calidad/` en la matriz |

## Ejecución

- Núcleo: `735 passed`.
- Flutter: `229 passed`, `flutter analyze` sin issues.
- Dispositivo `ZY22FWT7TP`: AUD-01…04, AUD-11…14 → **8/8 en verde**.
- Arquitectura, trazabilidad (34 requisitos), contratos congelados y `generar-seguridad.py --comprobar` (23 archivos): OK.

## Límite

`latencia_p95_ms` queda `null` hasta añadir duración al contrato C-04→C-03; no se inventa un valor. LangSmith sigue restringido a dev/CI y producción usa `TrazadorEnLog`.

Siguiente: S8/S9 — Stripe sandbox y pago tras aprobación.
