# NVIDIA NIM es el proveedor de lenguaje del asistente (E-01)

Estado: aceptada (2026-11-23). Cierra D-05 y D-28; sustituye la propuesta del ADR 0019 (modelo y trazas autoalojados), que queda como alternativa descartada.

**Contexto.** `ModeloNoConfigurado` hacía que toda ejecución del grafo terminara `incompleta` (D-05 abierta). El ADR 0019 proponía un modelo local en GPU, pero D-32 no está confirmada: la estación tiene una RTX 4050 de 6 GiB sin `nvidia-container-toolkit`, así que un contenedor rootless no ve la GPU. El piloto necesita un proveedor real antes de la entrega del 30-nov.

**Decisión.**
1. E-01 es **NVIDIA NIM**, API compatible con OpenAI, `base_url=https://integrate.api.nvidia.com/v1`.
2. Cadena invertida: principal `poolside/laguna-xs-2.1` (pequeño), fallback `minimaxai/minimax-m3.1-flash`. Fijados el 2026-11-23 contra el catálogo real de la clave: ambos devuelven `json_object` válido. Los modelos previstos en el plan inicial (`llama-3.1-8b-instruct`, `mistral-nemo`, `nemotron-super-49b`) no están disponibles para esta cuenta (404/timeout), así que se sustituyeron sin cambiar el contrato `ModeloDeLenguaje`.
3. La API key se guarda como **Podman secret `nim_api_key`** y se lee solo por archivo (`NIM_API_KEY_FILE`) mediante el helper `leer()`. Queda prohibido exponerla como variable de entorno.
4. La red `salida` solo permite `integrate.api.nvidia.com` (allowlist en código, ADR 0009). El tier gratuito se declara en la Matriz como prototipado, sin SLA.
5. E-02 (LangSmith) queda opcional: RNF-06 se cumple hoy con `TrazadorEnLog` y enmascarado previo.

**Riesgo aceptado.** Los datos técnicos de la PYME salen a un proveedor externo (LLM02:2025) y el tier gratuito tiene límites de RPM sin garantía. Mitigaciones: enmascarado de nombres, correos y `numero_serie` antes de la llamada; salida validada con Pydantic; Tools fijas por agente; never el modelo decide la PYME; fallback chain y terminación `incompleta` si se agota.

**Consecuencias.** `ModeloNoConfigurado` se retira del camino crítico; se añade `modelo_nim.py` como adaptador de salida sin tocar el dominio (seam `ModeloDeLenguaje`). La Matriz §2/§6.2 y `docs/arquitectura/c4.md` pasan E-01 a NIM.

**Alternativas descartadas.** Modelo local en GPU (D-32 sin confirmar); adaptador demo determinista (no demuestra un proveedor real); proveedor externo sin allowlist (API7:2023).

**Enmienda (2026-12-05, WP-07).** Render no ofrece secretos montados como archivo. La excepción ya no es materializar la clave en `/tmp`: `entrypoint.sh` la entrega a C-04 por un pipe en memoria (`NIM_API_KEY_FILE=/dev/stdin`) y borra `NIM_API_KEY` antes del `fork`, así que el hijo no la hereda y no queda archivo con el secreto. Sigue prohibido exponerla como variable en el proceso de C-04. La rotación de la clave filtrada es HITL de Seguridad (DT-83).
