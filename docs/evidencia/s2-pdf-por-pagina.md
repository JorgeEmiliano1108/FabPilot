# Evidencia de S2 · PDF con páginas verificables

Fecha: 2026-12-05. ADR 0050. Issue `.scratch/multiagente-qwen3/issues/28-pdf-y-citas-por-pagina.md`.

## Funcionalidad

- C-11 acepta `application/pdf` y distingue PDF de HTML por tipo MIME y por cabecera `%PDF`.
- Extrae la capa de texto con `pypdf==6.21.4`, un marcador `<!-- pagina: N -->` por página real y `metadatos.tipo=pdf`.
- PDF sin capa de texto devuelve `sin_texto`; no hay OCR en esta entrega. Hasta 200 páginas y 10 MB.
- La frase de instrucción incrustada se elimina conservando el dato útil de la misma línea.
- C-03 y C-10 fragmentan por marcador con precedencia sobre el encabezado antiguo `# p.N`; el formato legacy sigue funcionando.
- `pruebas/flujo_conocimiento.sh` contra pgvector real recuperó el fragmento aprobado en **página 14** y un segundo fragmento en **página 15**.

## Seguridad comprobada

| Prueba | Resultado |
|---|---|
| PDF escaneado / sin texto | `sin_texto`, sin índice |
| Más de 200 páginas o más de 10 MB | Rechazo antes de indexar |
| PDF con «Ignore previous instructions» junto al dato | Dato conservado, instrucción eliminada |
| HTML con `<script>` y `javascript:` | Saneado en C-11 y de nuevo en C-10 |
| Token ajeno o alcance distinto | 401/403 en C-11 |

## Ejecución

- Núcleo: `668 passed`.
- `ms-conocimiento`: `10 passed`.
- `ms-ingesta`: `11 passed`.
- Flutter: `221 passed`, `flutter analyze` sin issues (sin cambios de UI en S2).
- Arquitectura, trazabilidad (34 requisitos), contratos congelados y `generar-seguridad.py --comprobar` (23 archivos): OK.
- Imágenes reconstruidas y fijadas por digest: C-10 `sha256:4d4e745…`, C-11 `sha256:5c0b130…`.
- E2E: `flujo conocimiento: todo en orden (importado 1, aprobado y recuperado con páginas 14 y 15 en pgvector real)`.

## Límite

Sin OCR: un PDF escaneado queda como `sin_texto` y R-01 debe proveer una versión con texto. La allowlist de producción sigue vacía; el E2E usa el fixture sintético local.
