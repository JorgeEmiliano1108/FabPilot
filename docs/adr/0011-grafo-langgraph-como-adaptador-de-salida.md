# El grafo de LangGraph vive en un adaptador de salida; el dominio fija las reglas

Estado: aceptada (resuelve la inconsistencia I-11 de la Matriz)

**Contexto.** Matriz §2.3 dice que `dominio` solo importa la biblioteca estándar y Pydantic, y RNF-02 prohíbe LangChain en el dominio. Pero la línea 153 dice que «el grafo de LangGraph es un caso de uso del dominio». Importar LangGraph en el dominio viola la tabla; aplicar la línea 153 literalmente rompe P-U06.

**Decisión.** Gana la tabla normativa (§2.3 y RNF-02). El dominio de C-04 contiene el caso de uso `EjecutarDiagnostico`, el controlador de límites (10 pasos, 60 s y tope de tokens, RNF-07), las herramientas T-01 a T-05 como puertos con sus límites, y el enmascarado de datos personales (RNF-06). El grafo de LangGraph (AG-01 a AG-04) se compila en `adaptadores/salida/grafo_langgraph.py`, que implementa el puerto `EjecutorDeGrafo` y llama al controlador del dominio en cada nodo.

**Consecuencias.** Cambiar de proveedor LLM o de librería de grafos sigue sin tocar el dominio, que es el propósito declarado de la Matriz. Los topes se prueban sin LangGraph ni LLM. Los nodos del grafo quedan en el adaptador y se prueban con integración.

**Alternativas descartadas.** Permitir LangGraph en el dominio: contradice RNF-02 y la prueba P-U06 tendría que excluirlo. Mover los límites al adaptador: la regla de negocio de RNF-07 quedaría fuera del dominio.
