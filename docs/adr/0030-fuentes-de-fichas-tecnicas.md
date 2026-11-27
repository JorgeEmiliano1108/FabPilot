# Las fichas técnicas vienen de un catálogo semilla, no de scraping en vivo

Estado: aceptada (2026-11-23). Decide RF-15/RF-16 para este MVP.

**Contexto.** El usuario pidió «web scraping de consulta» para dar conocimiento de marca/modelo/componentes al asistente. No hay una API pública estable y consistente para las fichas de las máquinas del simulador: consultar sitios de fabricantes exige contrato corporativo o parsear HTML frágil, con riesgo de TOS, inyección indirecta (LLM01) y fallos silenciosos. El MVP se entrega el 30-nov.

**Decisión.**
1. Se define el puerto `BuscadorDeFichas` con contrato `buscar(marca: str, modelo: str) -> FichaTecnica`.
2. El adaptador por defecto es `BuscadorCatalogoSemilla`: datos curados, con `fuente`, `url_oficial` y `fecha_verificacion`. Toda ficha requiere **aprobación humana de R-01** antes de entrar al diagnóstico.
3. `BuscadorFuenteVerificada` es un **stub documentado**: expone la interfaz y el formato esperado de respuesta, sin integración real.
4. **No hay scraping en vivo en el MVP.** RF-16 queda como post-MVP con plan explícito: una sola fuente, lista blanca de hosts, caché, timeout, sanitización anti-inyección y selector versionado, con aprobación humana antes de usar cada ficha.

**Riesgo aceptado.** El catálogo semilla puede estar incompleto o desactualizado (veracidad no verificable). Mitigación: cada ficha lleva fuente y fecha de verificación; el diagnóstico cita el ID de la ficha como `Evidencia`; sin ficha aprobada, el agente AG-05 no propone marca/modelo.

**Consecuencias.** `docs/MATRIZ_TRAZABILIDAD.md` registra RF-16 como no verificable en esta entrega, con dueño post-MVP (responsable de producto + asesor legal) y justificación. Las pruebas de contrato cubren el puerto y el stub, no tráfico de red.

**Alternativas descartadas.** Scraping de una sola fuente en el corte (no cabe y no es defendible sin selector versionado); búsqueda web abierta (inyección indirecta y SSRF, API7:2023); inventar fichas en el modelo (LLM09).
