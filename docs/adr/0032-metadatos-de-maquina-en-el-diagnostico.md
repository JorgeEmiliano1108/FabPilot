# Los metadatos de la Máquina entran al Diagnóstico como Evidencia

Estado: aceptada (2026-11-23).

**Contexto.** El diagnóstico solo recibía lecturas y paros. Para que AG-05 cite la ficha técnica hacen falta marca, modelo y componentes, y el usuario pidió también fecha de compra y número de serie en el contexto. Los metadatos son datos de la PYME: no pueden viajar sin control a NIM (RNF-06, LLM02:2025).

**Decisión.**
1. `Maquina` incorpora `fecha_compra` (≤ hoy), `numero_serie` (único por PYME), `marca` y `modelo`. Los componentes viven en el catálogo (`Componente`), no en la Máquina.
2. El `ContextoDeAlerta` de C-04 pasa a incluir `metadatos: MetadatosDeMaquina` con `marca`, `modelo`, `fecha_compra` y `numero_serie`.
3. Antes de enviar anything a NIM, `_datos_para_el_modelo` enmascara `numero_serie` (y cualquier nombre/correo) y mantiene solo IDs y datos técnicos. `marca` y `modelo` viajan como **datos delimitados**, nunca como instrucción (LLM01).
4. La ficha y los componentes se citan por su ID dentro de `evidencia` (`F-12`, `C-7`). El diagnóstico sin ficha aprobada no inventa marca/modelo.
5. La validación de campos vive en el serializador de C-03 y se refleja en la Matriz (RF-03).

**Riesgo aceptado.** El número de serie es un identificador sensible que el operador necesita ver en pantalla. Mitigación: se muestra en la app, nunca se envía a NIM ni a trazas; `test_datos_enmascarados_antes_de_nim` verifica el payload.

**Consecuencias.** Cambia el serializador de `Maquina`, el contrato OpenAPI del núcleo, `ContextoDeAlerta`, el caso `EjecutarDiagnostico` y las pruebas `test_privacidad.py`, `test_grafo.py` y `test_aislamiento_pyme.py`.

**Alternativas descartadas.** Enviar metadatos completos a NIM (fuga LLM02); poner los componentes como texto libre en la Máquina (pierde integridad y trazabilidad); ocultar fecha de compra (el usuario la pidió explícitamente).
