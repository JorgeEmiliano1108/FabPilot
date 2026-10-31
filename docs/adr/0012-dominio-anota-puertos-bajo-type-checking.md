# El dominio anota los puertos solo bajo `TYPE_CHECKING`

Estado: aceptada (resuelve la inconsistencia I-12 de la Matriz §2.3)

**Contexto.** §2.3 dice que `dominio` contiene los casos de uso y solo importa la biblioteca estándar y Pydantic, y que `puertos` puede importar `dominio`. Pero un caso de uso necesita los tipos de los puertos que consume. Importarlos en ejecución crea una dependencia dominio → puertos que invierte las capas.

**Decisión.** Los casos de uso anotan sus puertos con importaciones dentro de `if TYPE_CHECKING:`; en ejecución no hay importación (Python 3.14 evalúa las anotaciones de forma diferida). import-linter usa `exclude_type_checking_imports = true`. Una prueba de AST exige que las importaciones en ejecución del dominio sean solo biblioteca estándar, Pydantic y el propio dominio.

**Consecuencias.** Las capas siguen siendo `arranque > adaptadores > puertos > dominio` sin ciclos en ejecución. Los verificadores de tipos sí ven la dependencia. Un desarrollador nuevo debe conocer esta excepción; está en la guía del componente.

**Alternativas descartadas.** Definir los Protocol dentro de `dominio` y dejar `puertos` vacío: contradice la estructura obligatoria de §2.3. Importar `puertos` desde `dominio` en ejecución: rompe la regla de dependencia.
