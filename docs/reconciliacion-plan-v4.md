# Reconciliación del Plan v4 contra la Matriz y CONTEXT

Estado: **propuestas pendientes de aceptación** (sesión `grill-with-docs`). Autoridad: `docs/MATRIZ_TRAZABILIDAD.md` + `CONTEXT.md`. El archivo `Plan_Desarrollo_FabPilot_v4.docx` se conserva sin editar como evidencia histórica; su portada dice Versión 5.0, emisión 30-nov-2026. Cada fila se resuelve **una por una** antes de tocar la línea base.

| ID | Contradicción | Evidencia | Respuesta recomendada | Estado |
|---|---|---|---|---|
| R-01 | `RF-20` significa *bitácora técnica* en el Plan y en Matriz §9.1/§9.5, pero *costo estimado* en §3.1/§4.3 | Plan T5/R20; Matriz §3.1, §4.3, §9.1, §9.5 | Renumerar el costo como **RF-24**; RF-20 queda solo para bitácora | Propuesta |
| R-02 | `RF-10` sigue Must en §3.1/§4.1/§4.3 mientras `RF-25` lo fusiona y §9.2 lo recorta | Matriz §3.1, §4.1, §4.3, §9.2, §9.6 | Marcar **Won't 30-nov** en todas las tablas; retirar el código muerto del tablero o declararlo excepción | Propuesta |
| R-03 | RF-09 dice "Hecho" e incluye "editar", pero la edición es deuda (D-27, §9.6, P-13 no impl.) | Plan T5/R12; Matriz §7 D-27, §9.6; DESIGN P-13 | Bajar "editar" a **Should post-MVP con versión objetivo**; dejar aprobar/rechazar como Must | Propuesta |
| R-04 | RF-19 usa "mantenimiento preventivo" y CONTEXT define **Mantenimiento sugerido** por fecha/riesgo; prioridad Should vs Could | CONTEXT L33-35; Plan T5/R19; Matriz §3.1, §4.3 | Adoptar el término del glosario y **unificar prioridad** | Propuesta |
| R-05 | RNF-08 ("responder rápido") contradice el checklist T17/R7, que afirma que no hay ambigüedad; P-I04 recortado | Plan T6/R8, T17/R7; Matriz §9.2 | Convertir en métrica "p95 < 500 ms con carga definida" o **Won't** con dueño | Propuesta |
| R-06 | LangSmith exigido en Matriz §2.1/§3.2/§4.2/§5.2, sustituido por `TrazadorEnLog` en Plan y §9.3 | Matriz §2.1, §3.2 RNF-06, §4.2 P-A01…A05; §9.3 | Actualizar todas las referencias a **`TrazadorEnLog`**; P-A04 ya no depende de LangSmith | Propuesta |
| R-07 | RNF-01 exige "solo 443" pero el Plan acepta 8443 documentado | Matriz §3.2; Plan T6/R1; Matriz §9.2/§9.3 | Una sola fila: 443 como compromiso y D-19 como **excepción con dueño y fecha** | Propuesta |
| R-08 | RNF-10/11/12 retirados, pero UC-02 sigue citando RNF-11 | Plan T6/R5, T9/R8; Matriz §9.6 | Eliminar los 3 IDs; UC-02 cita **INT-01** | Propuesta |
| R-09 | Matriz invoca HU, CQ-01…10, "Tabla A1" y DoD que el `.docx` no contiene (0 `HU-`, 0 DoD) | Matriz §4.1, §4.3; `.docx` (17 tablas) | Declarar que esas HU/CQ viven en documento externo **o** incorporarlas; mientras tanto, marcar la trazabilidad como nominal | Propuesta |
| R-10 | CONTEXT prohíbe "downtime" y "borrador de orden", pero la Matriz los usa | CONTEXT L41/L59/L72; Matriz §1.1 O-02, §4.1 RF-05, §3.1 RF-08 | Sustituir por **Paro** y **Borrador** en la Matriz | Propuesta |
| R-11 | Versión 5.0 en portada del Plan vs "Borrador para validación" en cabecera de la Matriz, con cambios que "mandan" sin control de cambios | `.docx` portada; Matriz L5-8, §9, §9.5, §9.6 | Registro de cambios con versión, fecha y dueño; línea base verificada solo la de contratos OpenAPI | Propuesta |
| R-12 | RF-13 retira los estados sin conexión en §9.3/DESIGN §3.3, pero DESIGN §8 P3 los sigue describiendo | Matriz §9.3; DESIGN §3.3, §8 P3 | Marcar explícitamente "diseño objetivo, no entregado" o retirarlos de la ficha P3 | Propuesta |

## Huérfanos y código sin requisito (para §4.1/§4.2)

- **RF-18** (importación CSV): implementada en `nucleo/aplicaciones/paros/importacion.py` e `importar.py`, con 3 archivos de prueba; §4.1/§4.2 no la listan y §4.3 cita P-S18/P-U11/P-I06 ausentes del catálogo.
- **RF-19** (mantenimiento sugerido): `nucleo/aplicaciones/mantenimiento/` funcionando, sin fila §4.1 ni ID de prueba.
- **RF-21, RF-22, RF-23**: implementadas y citadas en §9.1/§9.5, sin fila §4.1, sin HU y probadas solo por nombre de archivo.
- **Endpoints sin fila**: `/api/v1/paros/importar/`, `/api/v1/notificaciones/sin-leer/`, `/api/v1/notificaciones/{id}/leer/`, `/api/v1/maquinas/panel/`, `/api/v1/auth/yo/`.

Nota positiva: los 4 SHA-256 de `docs/contratos/CONGELADOS.md` coinciden con los archivos y el contrato se actualizó en el mismo commit (`1a3de5d`). Esa sí es una línea base controlada.
