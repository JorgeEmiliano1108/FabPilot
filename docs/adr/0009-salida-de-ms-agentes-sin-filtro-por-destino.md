# Salida de ms-agentes a internet sin filtro por destino

Estado: riesgo aceptado

**Contexto.** La Matriz §6.4 dice que C-04 sale «solo a E-01 y E-02», pero una red de Podman no filtra por dominio. Un proxy de salida sería un componente nuevo, y el alcance prohíbe añadirlos.

**Decisión.** La red `salida` solo conecta a C-04. Los destinos se limitan en el código del adaptador (lista fija de hosts permitidos, rechazo de cualquier URL recibida como dato: API7:2023) y se prueba con una prueba de seguridad.

**Consecuencias.** Un fallo del adaptador podría abrir otras salidas. Mitigación: pruebas, sin ejecución de código en los agentes (LLM01). Recomendado: proxy de salida con lista blanca después del MVP.

**Alternativas descartadas.** Proxy de salida: componente nuevo. Reglas de cortafuegos del anfitrión: no portables.
