# C-04 persiste su Diagnóstico en C-03 con SA-02

Estado: aceptada (2026-12-01).

**Contexto.** C-04 devolvía `ResultadoDeEjecucion` a C-05, que solo conservaba `traza_id`; C-03 nunca recibía causa ni evidencia. La app mostraba un diagnóstico sembrado, no el resultado del grafo. Persistir en C-05 mezclaría responsabilidades y obligaría a retransmitir el contenido por un servicio que solo calcula riesgo.

**Decisión.**
1. C-04 persiste su propio resultado mediante el puerto `RegistroDeDiagnosticos` y el adaptador HTTP `ClienteNucleo`, con token SA-02 y alcance nuevo `diagnosticos:crear` sobre `POST /api/interno/v1/diagnosticos/`.
2. La PYME y la Máquina salen del token y se validan contra la Alerta. No existe campo `pyme_id` en el cuerpo.
3. La escritura es idempotente por Alerta (`Diagnostico.alerta` es `OneToOne`); el primer resultado gana. Un reintento devuelve 200 sin duplicar Diagnóstico ni Evidencia.
4. Cada referencia citada se verifica antes de escribir. `L-` pertenece a C-06 y ya la obtuvo T-01; `P-`, `F-` y `C-` deben resolverse en la PYME y la Máquina, con ficha/componente aprobados. Una referencia ajena o inventada devuelve 422 y no escribe nada (LLM09, API1:2023).
5. La Evidencia se guarda como foto del momento (`referencia`, `tipo`, `resumen`, `fecha`), enmascarada por C-04 antes de enviarse. C-03 no llama a C-06 para resolver `L-`. Se persisten también `incompleto` y `sin_evidencia_suficiente`.
6. Si C-03 no responde, C-04 registra `diagnostico_no_persistido` y responde igual: un fallo aguas abajo no rompe el lote de C-05, pero queda observable.

**Riesgo aceptado.** La foto puede quedar desactualizada si cambia la ficha después; es correcto para una decisión ya tomada. El resumen está acotado a 200 caracteres y enmascarado; una referencia `L-` forgery sigue siendo posible para quien ya tenga SA-02, cuenta de servicio de confianza.

**Consecuencias.** Matriz §6.2/§6.3, OpenAPI de C-03 (contrato congelado), migración `0002` de `alertas`, nuevo puerto y adaptador en memoria, y pruebas de negación por cuenta/alcance/PYME/referencia.

**Alternativas descartadas.** C-05 retransmite el resultado (acopla riesgo con diagnóstico); C-03 consulta a C-04 por `traza_id` (estado adicional y otra llamada); fiarse del cuerpo para la PYME (IDOR).
