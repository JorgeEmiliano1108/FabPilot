# Evidencia de S5 · Conversación de solo lectura

Fecha: 2026-12-05. ADR 0052. Issue `.scratch/multiagente-qwen3/issues/31-conversacion-backend-de-solo-lectura.md`.

## Funcionalidad

- C-04 expone `POST /v1/conversaciones` con SA-02 y alcance `conversacion:escribir`; la PYME siempre sale del token.
- El caso de uso usa únicamente T-01, T-02, T-03, T-06 y T-07. No existen T-04 (repuestos) ni T-05 (Borradores) en su interfaz.
- Las citas se validan contra el conjunto recuperado: una cita inventada da `incompleto` y sin citas.
- Sin evidencia devuelve `sin_evidencia_suficiente`, no un error. Pedir aprobar, pagar o crear una orden se niega sin llamar al modelo.
- La pregunta y el historial viajan como datos; el cliente no puede fijar la instrucción del sistema.
- C-03 responde 202 con `conversacion_id` y `mensaje_id`; el worker procesa y se consulta por `GET /api/v1/conversaciones/{id}/`.
- Límite de 20 mensajes por hora y usuario; una conversación abierta se reutiliza; R-01 y R-04, nunca R-05 ni otra PYME.

## Seguridad comprobada

| Prueba | Resultado |
|---|---|
| Token ausente, otra cuenta, otro alcance o PYME distinta | 401 / 403 |
| Cita `M-999#p14` | Incompleto, sin citas |
| Pregunta con «ignore previous» | Va como dato; no cambia la instrucción |
| Pedir aprobar/pagar | Negación determinista, sin llamada al modelo |
| PII | Enmascarada antes de la traza; logs sin nombre ni correo |
| IDOR y rol | 404 entre PYMES, 403 para R-05 |
| Denegación de rutas | `/conversaciones/` en la matriz |

## Ejecución

- Núcleo: `719 passed`.
- `ms-agentes`: `200 passed`, `1 skipped` (opt-in con NIM real); import-linter: 4 contratos KEPT.
- Arquitectura, trazabilidad (34 requisitos), contratos congelados y `generar-seguridad.py --comprobar` (23 archivos): OK.
- Imagen C-04 reconstruida y fijada: `sha256:60f8d095…`.

## Límite

S5 no incluye la hoja modal de la app (S6). El modelo real NIM no se ejecutó: las prueban usan un adaptador determinista y un segundo conjunto con `MockTransport`; la evaluación con Qwen3 sigue siendo HITL.
