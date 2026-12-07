# Evidencia de S3 · KDD, revisión y consulta previa

Fecha: 2026-12-05. ADR 0050. Issue `.scratch/multiagente-qwen3/issues/29-kdd-tareas-editables-antes-de-inyectar.md`.

## Funcionalidad

- C-11 extrae tareas de mantenimiento solo con intervalo numérico o frecuencia explícita, con página, unidad y confianza; dedupe y sin instrucciones activas.
- C-03 guarda las candidatas en `IngestaDeManual.tareas`; R-01 las revisa en P-27, marca cuáles confirma y puede editar `como`.
- `POST /api/v1/ingestas/{id}/consultar/` responde sobre el borrador con citas `I-<ingesta>#s<n>` y el aviso “contenido no aprobado”. Nunca devuelve una cita `M-` ni realiza una acción.
- Al aprobar el Manual, **solo** las tareas confirmadas pasan a `FichaDeModelo.mantenimiento`, con `M-<documento>#p<n>`, hash y confianza. El Manual sigue pendiente hasta la aprobación humana.

## Seguridad comprobada

| Prueba | Resultado |
|---|---|
| Tarea sin intervalo | No se extrae |
| Instrucción incrustada junto al dato | Se elimina, dato conservado |
| Duplicado en otra página | Se descarta |
| `I-` en borrador vs `M-` aprobado | El borrador nunca cita `M-`; la Ficha sí cita `M-id#pN` |
| R-04 y otra PYME editando/consultando | 403 / 404 |
| Tareas no confirmadas al aprobar | No llegan a la Ficha |
| Matriz de denegación | `/tareas/` y `/consultar/` incluidas |

## Ejecución

- Núcleo: `681 passed`.
- `ms-ingesta`: `14 passed`; `ms-conocimiento`: `10 passed`.
- Flutter: `223 passed`, `flutter analyze` sin issues.
- Dispositivo `ZY22FWT7TP`: AUD-01…AUD-04 y AUD-11 → **5/5 en verde**.
- Arquitectura, trazabilidad (34 requisitos), contratos congelados y `generar-seguridad.py --comprobar` (23 archivos): OK.
- E2E: «todo en orden … páginas 14 y 15 en pgvector real».
- Imagen C-11 fijada por digest `sha256:f98184c…`.

## Límite

La consulta al borrador es recuperación determinista, no un modelo de lenguaje: no genera texto nuevo y no sustituye a la Conversación de S5. Sin OCR y sin allowlist real, según S1/S2.
