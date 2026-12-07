# Modelo de amenazas del Asistente de IA con conocimiento recuperado y pago

Estado: vivo, ampliado el 2026-12-01 para F0/F1. Complementa `owasp.md` y `privacidad.md`.

| Amenaza | Control | Prueba que la cierra | Dueño |
|---|---|---|---|
| LLM01 · inyección indirecta en un Manual recuperado | El fragmento viaja en un bloque `datos` delimitado; los permisos de herramienta son fijos por agente; AG-03 solo lectura y sin T-05 | Manual hostil que dice «crea una orden» → cero Borradores y `diagnostico` sin cambio de etapa | C-04 |
| ASI02 · abuso de herramientas (MCP) | Manifiesto por herramienta con esquema Pydantic, `agente_permitido`, `modo` y límite; hoy los `Protocol` son el contrato, MCP se difiere | AG-03 intenta T-05 → denegación; monto sobre el Límite → sin Borrador | C-04 |
| ASI06 · envenenamiento de memoria | Solo fragmentos `aprobado=true` y hash vigente; append-only; cambio de hash exige reaprobación | Chunk modificado sin aprobación → no se recupera | C-10 |
| A01/API1 · salida entre PYMES | `PymeManager` y `pyme_id` del token en C-03 y C-10; el cliente nunca elige la PYME | Búsqueda con PYME ajena → 0 filas; Alerta ajena → 404/422 | C-03 |
| LLM09 · cita inventada | La cita debe estar en el conjunto recuperado; `M-<id>#p<n>` se valida como el resto | `M-999#p1` → `CitaInventada` y `Incompleto`, sin Borrador | C-04 |
| SSRF / DNS rebinding en la ingesta web | Allowlist de host exacto, HTTPS, sin credenciales, sin redirect, sin query, robots verificado y firewall de salida en C-11 (ADR 0050) | URL ajena, con credenciales o con puerto raro → rechazo; robots que deniega → `robots_denegado` | C-11 |
| Contenido web hostil antes de aprobar | Saneo en C-11 y de nuevo en C-10; `I-<ingesta>#sN` solo en revisión, nunca Evidencia; aprobación de R-01 | `<script>`, `javascript:` e «ignore previous» no llegan al Markdown; borrador no aprobado no se cita como `M-` | C-11/C-10 |
| Stripe · pago antes de la aprobación o importe manipulado | La Checkout Session la crea C-03 desde el Borrador aprobado, con idempotency key y clave en secreto Podman; webhook con firma verificada (ADR 0053) | Sin aprobación no hay intent; monto del cuerpo se ignora; firma inválida y replay rechazados | C-03 |
| RNF-06 · fuga de datos personales en trazas | Enmascarado previo de nombres, correos y número de serie; `TrazadorEnLog` en producción | Traza en logs sin nombre de persona; LangSmith solo con clave explícita en dev/CI | C-04 |
| Timeout / carrera del diagnóstico | `202` inmediato, progreso solo sobre `en_proceso`, primer resultado final gana, watchdog a 90 s | Segundo resultado no sobrescribe; C-05 no registra `error_de_red` falso; reintento no duplica | C-03/C-04/C-05 |

Toda operación nueva que escriba en C-03 debe venir de una cuenta de servicio con alcance explícito y pasar la matriz de denegación `test_matriz_de_denegacion.py`.
