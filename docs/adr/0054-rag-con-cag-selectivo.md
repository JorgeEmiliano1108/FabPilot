# Mejorar la respuesta: RAG primario con CAG selectivo, nunca uno solo

Estado: aceptada (2026-12-05) para la siguiente iteración de calidad.

**Contexto.** Hoy la respuesta se apoya en RAG local: `ms-conocimiento` recupera Fragmentos aprobados por PYME, marca y modelo, y T-07 los entrega a C-04 con cita `M-<documento>#p<n>`. Las citas se validan contra el conjunto recuperado y el borrador no aprobado usa `I-`. La pregunta del responsable es si conviene RAG+CAG o uno solo.

**Decisión.**
1. **RAG sigue siendo la fuente de verdad**: es dinámico, se actualiza cuando R-01 aprueba o revoca un Manual, conserva hash, fecha y página, y permite citar la página exacta. CAG no sustituye esa procedencia.
2. **CAG solo como acelerador de un subconjunto estable**: la Ficha de modelo aprobada y, como máximo, las N tareas de mantenimiento más consultadas por marca/modelo pueden precargarse en el contexto fijo de la conversación con su hash y versión. Nunca Manuales completos ni contenido no aprobado.
3. **Invalidación explícita**: si cambia el hash de la Ficha o se aprueba/revoca un Manual, se descarta la caché de esa PYME/modelo antes de la siguiente respuesta. TTL máximo de 24 h. Sin invalidación, CAG queda deshabilitado.
4. **CAG sin citas nuevas**: el texto precargado conserva su `M-`/`F-` original; si el modelo usa conocimiento cacheado sin una referencia verificable, la respuesta se rechaza igual que una cita inventada.
5. **Mejoras prioritarias antes de ampliar contexto**: re-ranking de fragmentos, filtro exacto por marca/modelo ya vigente, poda por similitud, separación estricta instrucción/dato, y evaluación con el dataset de 20 páginas y 30 preguntas (S3/S7). El feedback de utilidad y corrección del Repuesto alimenta ese dataset.
6. **No CAG por sí solo**: congela conocimiento, no da procedencia por página, consume ventana de contexto y puede responder con datos caducados. No RAG por sí solo sin las mejoras anteriores: añade latencia y recupera fragmentos irrelevantes.

**Riesgo aceptado.** CAG introduce estado en memoria y requiere invalidación; si falla, se cae a RAG normal sin degradar la respuesta. Se mide su efecto con latencia p95, tasa de `sin_evidencia_suficiente`, citas válidas y utilidad reportada.

**Consecuencias.** Próxima rebanada de calidad: `ContextoEstableDeModelo` con clave `(pyme, marca, modelo, hash)`, re-ranking y evaluación antes de activar CAG en producción. No cambia los contratos HTTP ni la app.

**Alternativas descartadas.** Sustituir RAG por CAG; indexar Manuales completos en el prompt; usar búsqueda web abierta; meter feedback del usuario directamente en el prompt sin revisión.
