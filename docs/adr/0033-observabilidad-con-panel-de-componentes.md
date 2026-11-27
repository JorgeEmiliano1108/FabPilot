# Observabilidad mínima: listados por PYME y panel de componentes

Estado: aceptada (2026-11-23).

**Contexto.** El tablero O-01…O-04 (RF-10, renumerado RF-25) no cabe en 72 h de una sola persona. El usuario pidió, en su lugar, un panel de componentes por PYME y que el Administrador vea alertas, diagnósticos y bitácora.

**Decisión.**
1. La observabilidad mínima son **listados filtrados por PYME**: alertas, diagnósticos y entradas de bitácora. Un recurso de otra PYME devuelve **404** (RF-02, API1:2023).
2. El **panel de componentes** muestra, por PYME: componente (nombre/tipo), máquina, estado (operativo/degradado), última lectura en `JetBrains Mono`, nivel de riesgo (chip con color + icono + texto) y filtro por máquina.
3. **RF-25 (tablero O-01…O-04) queda fuera del MVP** y se declara no verificable en la Matriz, con dueño post-MVP y justificación.
4. La app presenta los listados y el panel con estados vacío/carga/error y el mismo chip de riesgo del glosario.

**Riesgo aceptado.** Sin el tablero no se miden O-01…O-04 en esta entrega. Mitigación: los datos crudos (paros, alertas) siguen guardados y el cálculo queda definido para el post-MVP.

**Consecuencias.** Matriz §4.1 y §4.3 pierden RF-25 del alcance; `DESIGN.md` incorpora el panel; se añaden pruebas de aislamiento por PYME sobre los listados.

**Alternativas descartadas.** Incluir el tablero recortando pruebas de seguridad (no negociable); mostrar datos de todas las PYMES en un panel global (aislamiento roto).
