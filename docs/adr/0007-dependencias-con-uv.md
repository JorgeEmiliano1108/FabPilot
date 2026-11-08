# Dependencias Python fijadas con uv

Estado: aceptada

**Contexto.** RNF-04 y A03:2025 exigen versiones fijadas y lockfiles; el Plan fija versiones al terminar el Sprint 0.

**Decisión.** `pyproject.toml` y `uv.lock` por componente Python. `uv` se ejecuta dentro de la imagen de construcción (multi-etapa), no en el anfitrión. Las imágenes finales no contienen `uv` ni compiladores.

**Consecuencias.** `pip-audit` y Trivy leen `uv.lock`. Las versiones vigentes al momento de fijar quedan en el `pyproject.toml` y el `uv.lock` de cada paquete.

**Alternativas descartadas.** `pip-tools`: más pasos. Poetry: no aporta sobre `uv` aquí.
