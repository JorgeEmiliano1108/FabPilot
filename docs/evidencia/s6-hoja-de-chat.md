# Evidencia de S6 · Hoja de chat desde Alerta y Notificación

Fecha: 2026-12-05. ADR 0022/0052. Issue `.scratch/multiagente-qwen3/issues/32-chat-modal-desde-alerta-y-notificacion.md`.

## Funcionalidad

- P-10 tiene una acción secundaria «Preguntar al Asistente»; la notificación con contexto `alerta` o `mantenimiento` tiene la misma acción.
- Ambas abren la misma hoja modal; no hay un destino nuevo en la barra inferior.
- La hoja envía la pregunta, muestra «En proceso», sondea hasta el resultado y pinta la respuesta con citas `M-<documento>#p<n>`.
- `PanelDeChat` es un organismo puro y `BurbujaDeMensaje` una molécula pura: no leen providers ni red. Las páginas cablean el repositorio.
- La hoja avisa de que el Asistente solo explica: no aprueba, no crea Borradores ni paga.

## Seguridad comprobada

| Prueba | Resultado |
|---|---|
| Cita visible | `M-11#p14 · p.14 · Manual VF-2` en pantalla |
| Acciones ausentes | No aparecen «Aprobar» ni «Pagar» (widget y AUD-13) |
| Contexto | La Alerta envía `alerta_id`; la notificación de mantenimiento envía `maquina_id` |
| Atomic Design | `ui/` sin Riverpod, red ni sesión; `flutter analyze` limpio |

## Ejecución

- Flutter: `227 passed`, `flutter analyze` sin issues.
- Dispositivo `ZY22FWT7TP`: AUD-01…04, AUD-11, AUD-12 y AUD-13 → **7/7 en verde**.
- Arquitectura, trazabilidad (34 requisitos), contratos congelados y `generar-seguridad.py --comprobar` (23 archivos): OK.

## Modelo del Asistente

El proveedor no cambió en S6: sigue siendo **NVIDIA NIM** (ADR 0028), `https://integrate.api.nvidia.com/v1`, con `poolside/laguna-xs-2.1` como principal y `minimaxai/minimax-m3.1-flash` como fallback, clave en el secreto Podman `nim_api_key`. La Conversación usa el mismo adaptador con un system prompt propio.
