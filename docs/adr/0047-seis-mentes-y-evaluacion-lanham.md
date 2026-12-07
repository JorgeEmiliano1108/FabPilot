# Las seis mentes son la rejilla de UX; Lanham es el marco de evaluación

Estado: aceptada (2026-12-01).

**Contexto.** El plan pedía «six minds (Whalen)» y «precisión del agente (Lanham)», y preguntaba si debían ser LangSmith o Langfuse. Son tres cosas distintas: un marco cognitivo de diseño, un marco de evaluación de agentes y una herramienta de trazas. Mezclarlas habría convertido una decisión de producto en una decisión de proveedor.

**Decisión.**
1. **Seis mentes** = John Whalen, *Design for How People Think*: **Vision, Wayfinding, Language, Memory, Decision, Emotion**. La Decisión aparece cuando las otras cinco funcionan. Se usa como rejilla de aceptación de P-10, P-12, panel de Manual y paso de pago: jerarquía y contraste; ubicación y vuelta atrás; vocabulario de `CONTEXT.md`; reconocer en vez de recordar; una acción principal consecuente; tono neutral sin urgencia falsa.
2. **Lanham** = Micheal Lanham, *AI Agents in Action*: capas funcionales (persona, acciones/herramientas, razonamiento/planificación, conocimiento/memoria, evaluación/feedback) y evaluación con feedback humano, LLM-as-judge y comportamiento observable. No es una herramienta ni un modelo.
3. La capa de evaluación mide: citas válidas (objetivo cero inventadas), tasa de `Incompleto`, utilidad reportada por la persona, corrección del Repuesto, latencia p95 y coste/tokens. El feedback humano se guarda en C-03 con PYME del token; el comentario se enmascara.
4. **Producción:** `TrazadorEnLog` con enmascarado previo (RNF-06). **Dev/CI:** LangSmith, ya cableado tras `LANGSMITH_API_KEY`, para datasets y experimentos anonimizados. **Langfuse autoalojado** queda como alternativa post-MVP si se quiere UI propia y cerrar D-05; no sustituye al marco de Lanham.
5. Cada rebanada añade al menos una prueba de funcionalidad, una de usabilidad y una de seguridad antes de cerrarse.

**Riesgo aceptado.** Las seis mentes no son todas automatizables: vision, language y decision se comprueban con revisión y prueba de usabilidad; wayfinding y memory con widget tests. Queda registrado en `DESIGN.md`.

**Consecuencias.** `CONTEXT.md` incorpora la rejilla y los términos nuevos; `DESIGN.md` la referencia por pantalla; la Matriz registra la capa de evaluación como no verificable en el MVP salvo el feedback básico.

**Alternativas descartadas.** Tratar LangSmith o Langfuse como el “modelo de Lanham”; añadir un destino nuevo a la barra inferior para las seis mentes; guardar feedback con nombre o correo sin enmascarar.
