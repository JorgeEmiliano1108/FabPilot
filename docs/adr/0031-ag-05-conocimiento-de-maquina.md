# AG-05 «Conocimiento de máquina» es un agente separado con T-06

Estado: aceptada (2026-11-23).

**Contexto.** El grafo de C-04 tiene AG-01 Supervisor, AG-02 Monitor, AG-03 Diagnóstico y AG-04 Abastecimiento, con enrutamiento determinista. El usuario pidió que el diagnóstico conozca marca, modelo y componentes. Mezclar esa consulta dentro de AG-03 haría opaque la traza y rompería la regla de herramientas fijas por agente (Matriz §6.3).

**Decisión.**
1. Se mantiene el **grafo LangGraph actual como «multiagente»**, con nombres de agente explícitos en cada nodo y trazabilidad por agente. No es un enjambre: el supervisor determinista sigue decidiendo el siguiente paso.
2. Se añade **AG-05 «Conocimiento de máquina»**, con una sola herramienta **T-06 `consultar_ficha`**, que llama al puerto `BuscadorDeFichas` (ADR 0030).
3. T-06 es **solo lectura**, usa siempre la `pyme_id`/`maquina_id` del `ContextoDeAlerta` y no acepta marca/modelo como dato del modelo: los obtiene de los metadatos de la `Máquina`.
4. El resultado entra al nodo de diagnóstico como `ficha` y sus IDs (ficha/componente) se añaden a `evidencia`. Si no hay ficha aprobada, el diagnóstico sigue siendo válido con lecturas y paros.

**Riesgo aceptado.** Más pasos en el grafo => más consumo. Mitigación: el `ControlDeEjecucion` sigue imponiendo 10 pasos, 60 s y tope de tokens; AG-05 consume un paso y su herramienta no escribe.

**Consecuencias.** Se amplían `dominio/herramientas.py` (T-06 y permisos por agente), `puertos/salida.py` (`BuscadorDeFichas`), `grafo_langgraph.py` (nodo AG-05), los adaptadores de memoria y HTTP, y las pruebas de contrato y de arquitectura.

**Alternativas descartadas.** Meter la consulta en AG-03 (pierde trazabilidad por agente); que el modelo elija la marca/modelo (violación de Matriz §6 y riesgo LLM09); agente autónomo con herramientas de escritura (Excessive Agency, LLM06).
