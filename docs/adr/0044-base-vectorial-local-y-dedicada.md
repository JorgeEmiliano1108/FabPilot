# La base vectorial del conocimiento es local y dedicada (pgvector)

Estado: aceptada (2026-12-01). Post-MVP, habilitante de F2.

**Contexto.** El diagnóstico solo cita hoy IDs de lecturas, paros y fichas aprobadas. Para citar un **Manual** con página hace falta recuperar fragmentos por similitud con filtro obligatorio de PYME. Pinecone contradice RNF-06 (los datos de planta no salen); ChromaDB añade un segundo motor a operar; `postgres:18-alpine` no trae la extensión `vector` y corre con `ReadOnly=true`, así que instalarla en C-07 obligaría a cambiar la imagen del núcleo y a compartir índice HNSW con las escrituras transaccionales.

**Decisión.**
1. La base vectorial es `pgvector/pgvector:pg18` (imagen fijada por digest, como el resto), en un contenedor `postgres-conocimiento` nuevo, red interna `datos-conocimiento`, base `conocimiento` y esquema `conocimiento`.
2. Los roles siguen el patrón de `infra/postgres/init-servicio.sh`: `svc_conocimiento` (selección/inserción/actualización en su esquema) y `mig_conocimiento` (dueño del esquema, crea la extensión y el índice; no corre en producción).
3. El módulo lógico `conocimiento` vive en C-03, que ya es dueño de la aprobación de fichas y de la Bitácora. Expone una operación de búsqueda al Asistente de IA y una de indexación a R-01. Si la carga o el aislamiento lo exigen, se extrae a `ms-conocimiento` sin cambiar el puerto `BuscadorDeConocimiento` de C-04.
4. Todo fragmento lleva `pyme_id`, `marca`, `modelo`, `documento_id`, `pagina`, `hash_contenido` y `aprobado`. El filtro por PYME y por `aprobado=true` es obligatorio en la consulta; el índice HNSW nunca se consulta sin él.
5. La cita del Asistente de IA es `M-<documento>#p<n>`; distingue el **Manual** de la **Ficha de modelo** (`F-<id>`) y del **Componente** (`C-<id>`).

**Riesgo aceptado.** Un contenedor más significa otra copia de seguridad y otro punto de fallo. Mitigación: si `postgres-conocimiento` no responde, la recuperación devuelve cero fragmentos y el diagnóstico termina `Sin evidencia suficiente` (resultado válido), nunca `Incompleto` por error de red.

**Consecuencias.** Nuevo quadlet/volumen/secretos, migración de `conocimiento`, dos bases en C-03 y contrato interno nuevo. Pruebas: extensión activa, índice usado, <150 ms en local, cero filas de otra PYME y cero fragmentos sin aprobación.

**Alternativas descartadas.** Pinecone (RNF-06 y latencia de red); ChromaDB (otro motor y otro formato de backup); ampliar C-07 (imagen del núcleo y carga mixta).
