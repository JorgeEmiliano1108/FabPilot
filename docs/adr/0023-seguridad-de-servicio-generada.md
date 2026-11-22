# El código de seguridad de los servicios se genera desde una sola fuente

Estado: aceptada (S2, 2026-11-15). Cierra DT-74 y DT-75; no cambia el token ni su reparto de claves (ADR 0006 v2).

**Contexto.** `seguridad.py` era idéntico byte a byte en C-04, C-05 y C-06; `config.py`, `token_servicio.py` y `tests/claves.py` también, salvo la línea del docstring del emisor. Eran unas 230 líneas de código y 460 de pruebas duplicadas, y el verificador del núcleo ya había divergido (`.pyme` y `set` frente a `.pyme_id` y `frozenset`). La guarda por hash de S7a detectaba la divergencia, pero no la impedía: seguía habiendo tres copias que había que tocar a mano.

**Decisión.**
1. **Una sola fuente:** `libs/seguridad_servicio/` contiene `verificador.py`, `config.py`, `token_servicio.py`, `base_de_datos.py` y `pruebas/claves.py`, con sus pruebas (33).
2. **Se genera, no se importa en ejecución:** cada servicio es una imagen independiente que copia solo `src/` y `tests/` (decisión D-g del ADR 0006). El paquete no se instala en las imágenes de los servicios.
3. **Generador:** `infra/scripts/generar-seguridad.py` escribe 12 archivos con la cabecera «GENERADO»: `seguridad.py`, `config.py`, `token_servicio.py` (solo quien emite), `base_de_datos.py` (solo quien tiene base) y `tests/claves.py`. El perfil de cada servicio —cuentas entrantes y valores por defecto de la base— vive en la tabla `SERVICIOS` del generador, no en tres archivos.
4. **Se comprueba, no se confía:** `--comprobar` falla si una copia se editó a mano, si falta o si sobra una copia con la cabecera. Lo ejecutan `pruebas/ci-local.sh`, `ci.yml` y el hook local de `.pre-commit-config.yaml`.
5. **El núcleo no se genera:** su adaptador es Django (`BaseAuthentication`, `Permission`), no FastAPI; se alinea a mano (`.pyme_id`, `frozenset`) y las pruebas de ambos lados cubren las mismas reglas.

**Consecuencias.** Una corrección de seguridad se hace una vez en `libs/` y se propaga regenerando; si se olvida, el CI falla en vez de dejar una copia vulnerable. Cuesta una imagen de pruebas más (`pruebas/ejecutar_libs.sh`) y un paso de generación en cada cambio que toque la fuente. Renombrar un archivo generado obliga a tocar la tabla del generador, a propósito.

**Verificado el 2026-11-15.** Librería 33 passed; ms-telemetria 102, ms-prediccion 81, ms-agentes 135 passed y 15 xfailed; núcleo 307 passed, 9 xfailed y **0 warnings**. `--comprobar` en 0 y falla (código 1) con la fuente mutada, una copia editada, una copia sobrante y una copia ausente. `copias_identicas.sh` se retira: lo sustituye esta comprobación, y `paridad_ci.sh` comprueba además que todo script citado por `ci.yml` o `ci-local.sh` exista (borrar uno da código 1), que es el error que la guarda por hash no veía.

**Modificado por ADR 0024 (S3, 2026-11-18).** El generador ya no produce solo seguridad: también copia `libs/observabilidad/` al núcleo y a los servicios (19 archivos en total). Las razones de una sola fuente, copia con cabecera «GENERADO» y `--comprobar` siguen vigentes; cambia el alcance, no la decisión.
