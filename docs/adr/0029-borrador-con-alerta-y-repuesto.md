# El Borrador referencia la Alerta y el Repuesto

Estado: sustituida por el ADR 0069 (2026-12-26). Antes aceptada (2026-11-23). Revisa D-24, que dejó `Borrador` sin claves foráneas a `Alerta` ni `Repuesto` porque esas entidades no existían en v0.1.0.

**Contexto.** D-24 fue una decisión de alcance, no de diseño: el `Borrador` se creaba con el ORM y el endpoint T-05 quedaba para v0.2. En este MVP `Alerta`, `Diagnóstico`, `Evidencia` y `Repuesto` entran (RF-06, RF-07, RF-08, RF-23), así que la relación debe ser explícita y verificable.

**Decisión.**
1. `Borrador` tiene `FK a Alerta` (`alerta`, `on_delete=PROTECT`) y `FK a Repuesto` (`repuesto`, `on_delete=PROTECT`), además de su `Máquina`.
2. Un borrador se origina en **como máximo una** Alerta; `alerta_id` es única por borrador (restricción en base).
3. El `Repuesto` debe pertenecer a la misma PYME que la Alerta; la validación vive en el caso de uso y se respalda con una restricción de base.
4. La migración `ordenes.0002_borrador_referencias` añade ambas columnas como nullable para no romper borradores históricos. El serializador de T-05 las exige en todo borrador nuevo (cero deuda nueva en el camino crítico); los borradores creados a mano por una persona pueden no tener Alerta, porque no hay una alerta que los origene.

**Riesgo aceptado.** La reversa de D-24 aumenta el acoplamiento del núcleo. Mitigación: las FK son `PROTECT`, por lo que no se puede borrar una Alerta que originó un borrador; la bitácora conserva la decisión humana.

**Consecuencias.** Se actualizan `ordenes/models.py`, su migración, `casos_de_uso.py`, el OpenAPI del núcleo y las pruebas `test_borradores.py` / `test_matriz_de_denegacion.py`.

**Alternativas descartadas.** Mantener el borrador sin FK y guardar los IDs en texto libre (pierde integridad referencial); FK nullable temporal sin backfill (deja huecos no trazables).
