# orjson local (sustituto de FabPilot)

`langgraph-sdk` importa `orjson` para serializar y deserializar JSON. El 2026-12-10 la
base de avisos publicó cuatro vulnerabilidades (PYSEC-2026-4403…4406: colisiones de hash,
overflow de heap y use-after-free) que afectan a **todas** las versiones de orjson
publicadas hasta 3.13.0, sin versión corregida en PyPI.

Este paquete implementa la superficie que usa `langgraph-sdk` sobre `json` de la
biblioteca estándar (Python puro, sin extensiones C):

- `loads()` acepta `str`, `bytes`, `bytearray` y `memoryview`, y rechaza `NaN`/`Infinity`
  como orjson.
- `dumps()` devuelve `bytes` compactos, admite `default=` y las opciones que usa
  `langgraph-sdk` (`OPT_NON_STR_KEYS`, `OPT_SERIALIZE_NUMPY` y el resto de la API común).
- `JSONDecodeError`/`JSONEncodeError` son los de `json`.

No es un reemplazo completo: las opciones de `PASSTHROUGH_*` y la serialización nativa de
NumPy se resuelven con `default=` o se ignoran. Tampoco exporta `Fragment` a propósito:
`langsmith._internal._orjson` importa varios nombres de una vez y, si `Fragment` no existe,
usa su propio respaldo sobre `json`, que además redacta secretos antes de serializar. Si se
añadiera `Fragment`, `langsmith` tomaría este paquete y perdería esa redacción. Cuando PyPI
publique un orjson corregido, se elimina `vendor/` y se vuelve al paquete oficial siguiendo
`docs/deuda-tecnica.md`.
