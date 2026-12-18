# Autenticación entre servicios: token JWT firmado con Ed25519 por cuenta (D-07, revisada por D-13)

Estado: aceptada (v2, decisión D-13 del responsable el 2026-11-07). La implementación va en PL-05 a PL-07 de `PLAN_v0.1.0.md`; el hallazgo A-1 de la auditoría se cierra con la prueba de falsificación de PL-07. La v1 (HS256, una clave por cuenta) estaba en «propuesta» y nunca se aceptó; esta v2 la sustituye en el mismo archivo.

**Contexto.** D-07 pide un token de servicio firmado con alcances por cuenta (SA-01 a SA-03; SA-05 es el token opaco de dispositivo y no cambia). Sin eso «red interna» equivale a confiar en todo. Con HS256 la misma clave firma y verifica, así que **quien puede verificar un token de una cuenta puede emitirlo**. Verificado el 2026-11-07 en `infra/quadlet/*.container`: `ms-telemetria` monta las claves de SA-01, SA-02 y SA-03; `django` y `ms-prediccion`, las de SA-02 y SA-03; `ms-agentes`, las de SA-01 y SA-02. Un servicio comprometido puede hacerse pasar por cualquier cuenta cuya clave monta, y como el claim `pyme` lo fija quien firma, elegir la PYME. Es el hallazgo A-1 de la auditoría del 2026-11-04 y rompe el mínimo privilegio de la Matriz §6.2.

**Estándares verificados** (rfc-editor.org, 2026-11-07):

| Estándar | Qué se verificó |
|---|---|
| RFC 7515, *JSON Web Signature* | Mayo de 2015, Proposed Standard. El parámetro de cabecera `kid` es «una pista sobre qué clave se usó para asegurar el JWS»; su estructura no está especificada y es una cadena que distingue mayúsculas |
| RFC 8037, *CFRG ECDH and Signatures in JOSE* | Enero de 2017, Proposed Standard. Define `EdDSA` como valor de `alg` en JWS y las curvas `Ed25519` y `Ed448` (tipo de clave `OKP`) |
| RFC 8032, *EdDSA* | Enero de 2017, Informational. Define el algoritmo de firma |
| RFC 9864, *Fully-Specified Algorithms for JOSE and COSE* | Actualiza la RFC 8037. **Depreca el identificador polimórfico `EdDSA` de JOSE** y registra `Ed25519` y `Ed448` como identificadores completamente especificados. La página no muestra mes; el aviso de copyright dice 2025 |

**Decisión.**
1. **Firma:** Ed25519, un par de claves por cuenta emisora (SA-01, SA-02, SA-03). Cada llamada entre servicios lleva `Authorization: Bearer <JWT>` con cabecera `alg=EdDSA` y `kid=<cuenta>` (por ejemplo `SA-02`), y los claims de la v1: `sub` (cuenta), `scope`, `pyme` y vida de 5 minutos [Supuesto, sin cambio]. Se usa `EdDSA` y no `Ed25519` porque **PyJWT 2.15.1 solo ofrece `EdDSA`** (comprobado con `jwt.algorithms.get_default_algorithms()`); ver Consecuencias.
2. **Reparto de claves (objetivo):**

| Contenedor | Clave privada (firma) | Claves públicas (verifica) |
|---|---|---|
| `ms-agentes` (C-04) | SA-02 | SA-01 |
| `ms-prediccion` (C-05) | SA-03 | SA-02 |
| `ms-telemetria` (C-06) | ninguna | SA-01, SA-02, SA-03 |
| `django` (C-03) | SA-01, cuando exista la llamada a C-04 y C-06 (hoy no hay cliente HTTP en el núcleo) | SA-03, y SA-02 cuando existan los endpoints de T-03 a T-05 |

   Cada contenedor monta **solo** las claves de esa tabla, como Podman secrets de solo lectura (RNF-09). La clave pública no es secreta, pero su integridad es crítica, por eso viaja por el mismo mecanismo.
3. **Verificación:** el verificador lee `kid` de la cabecera, lo busca en su lista de claves públicas permitidas (si no está, 401), exige `alg=EdDSA` (rechaza HS256, `none` y cualquier otro), verifica la firma, comprueba que `sub` coincide con `kid` y exige `exp`, `sub`, `scope` y `pyme`. Después se aplican las listas de cuentas y alcances que ya existen en cada servicio. Esto sustituye la lectura de `sub` sin verificar, que es lo que marca Semgrep (`unverified-jwt-decode`, 4 hallazgos del escaneo del 2026-11-07).
4. **Dependencia:** `pyjwt[crypto]==2.15.1` en `nucleo`, `ms-telemetria`, `ms-prediccion` y `ms-agentes`, con **`cryptography` 50.0.2** (estable vigente consultada en PyPI el 2026-11-07, publicada el 2026-09-30, sin retirar, con rueda `cp311-abi3` para Linux x86_64) y, por dependencia, `cffi` 2.1.1 y `pycparser` 3.12, fijadas en los `uv.lock`.

**Verificado al aplicar esta decisión (2026-11-07).** Con PyJWT 2.15.1 y `cryptography` 50.0.2: la firma y la verificación con Ed25519 funcionan, el `kid` viaja en la cabecera y se rechazan una firma hecha con otra clave privada (`InvalidSignatureError`), un token HS256 (`InvalidAlgorithmError`), `alg=none` (`InvalidAlgorithmError`) y un token vencido (`ExpiredSignatureError`). Con la dependencia añadida, las suites siguen igual (`nucleo` 40 passed y 9 xfailed; `ms-telemetria` 75; `ms-prediccion` 51; `ms-agentes` 105 passed y 15 xfailed) y Trivy no informa ningún hallazgo nuevo en las cuatro imágenes: 9 antes y 9 después en cada una, sin secretos, con los `.tar` regenerados y comprobado que contienen la imagen actual con `cryptography` 50.0.2. (Una primera comparación hecha el mismo día no fue válida: `podman save -o` no sobrescribe un archivo existente y se escaneó la imagen anterior. Se repitió y esta es la válida.)

**Verificado en PL-06 (2026-11-08).** Los cuatro paquetes firman y verifican como describe la decisión; el código está en `main`.
- **Variables:** `JWT_SA_0X_PRIVADA` (ms-prediccion SA-03, ms-agentes SA-02) y `JWT_SA_0X_PUBLICA` (ms-telemetria SA-01, SA-02, SA-03; ms-prediccion SA-02; ms-agentes SA-01; núcleo SA-02, SA-03), cada una también como `_FILE`. Una clave que no es Ed25519 impide arrancar y el mensaje no la muestra. El núcleo conserva hoy SA-02 y SA-03; el reparto de la tabla lo completa PL-07.
- **Reglas del verificador (iguales en los cuatro):** `kid` elige la pública; solo `EdDSA`; se exigen `exp`, `sub`, `scope` y `pyme`; `sub` debe ser igual a `kid`; `pyme` debe ser entera y no booleana. Todo fallo da el mismo 401. En los tres servicios, una `pyme` no numérica antes producía un 500, porque la conversión estaba fuera del `try`.
- **Pruebas:** ms-telemetria 90, ms-prediccion 69, ms-agentes 123 (15 xfailed, sin cambio), núcleo 48 (9 xfailed, sin cambio); import-linter cumple 4 contratos por servicio y P-U06 detecta la importación prohibida. Los pares de prueba se generan en memoria; gitleaks no encuentra fugas y `claves_de_servicio.sh` da «todo en orden». Con mutaciones se comprobó que cada comprobación del verificador (`sub = kid`, `pyme`, algoritmo, claims exigidos) hace fallar al menos una prueba en los cuatro paquetes.
- **Semgrep:** 0 hallazgos ERROR (antes 4 de `unverified-jwt-decode`). Se midió con la misma imagen y configuración que `ci-local.sh` pero con `--network host`, porque desde la red de Podman el contenedor no alcanzó `semgrep.dev` (`Network unreachable`) mientras el host sí; `ci-local.sh --seguridad` falló por esa causa y no por un hallazgo.
- **Estado intermedio hasta aplicar PL-06 a PL-10 a la pila en marcha:** los Quadlet del repositorio ya montan solo las claves Ed25519 (PL-07) y el código ya no lee `clave_sa0X`, pero las unidades en ejecución siguen con la configuración anterior. Para aplicarlo hay que ejecutar `infra/scripts/migrar-nucleo.sh`, `infra/scripts/instalar.sh` y reiniciar las unidades.
- **A-1 sigue abierto** en este punto; PL-07 lo cierra en el código (ver abajo).

**Verificado en PL-07 (2026-11-08).** Cada contenedor monta solo las claves de la tabla del reparto.
- **Montaje:** `pruebas/seguridad/montajes_de_claves.sh` lee los Quadlet y comprueba, contra esa tabla, qué secretos monta cada contenedor, que la variable `JWT_SA_0X_*_FILE` apunta al montaje, que cada privada está en un solo contenedor con `uid=10001` y `mode=0400`, y que no queda ninguna referencia a `clave_sa0X` ni `CLAVE_SA_0X` fuera de comentarios (HS256 retirado de las unidades y de `secretos.sh`). Era roja antes del cambio (5 fallos) y está en verde; se comprobó que detecta seis defectos (privada ajena, falta de `mode`, pública ausente, clave HMAC reintroducida, variable huérfana, privada repetida). Entra en `ci-local.sh` como etapa por defecto. El generador de Quadlet de Podman 5.8.9 acepta las unidades y emite los `--secret` esperados.
- **Falsificación:** `pruebas/seguridad/falsificacion_jwt.sh` levanta ms-telemetria, ms-prediccion y ms-agentes en una red desechable, en modo memoria y con las **claves públicas reales** de los secretos, y un cliente firma con cada privada real. Para cada servicio, toda combinación de firma de X, `sub` Y y `kid` ajenos da 401; el token legítimo da 200 (ms-telemetria y ms-agentes) o 404 (ms-prediccion, autenticado sin puntaje); también dan 401 HS256 con la pública como secreto, `alg=none` y un token vencido. 60 casos OK. Con una versión de ms-telemetria sin la comprobación `sub = kid`, la prueba falla con 6 suplantaciones aceptadas, y vuelve a pasar con el código restaurado. No imprime claves ni tokens, y no toca la pila: usa imágenes con la etiqueta `:falsificacion`.
- **Semgrep y gitleaks** sobre `main` con estos archivos: 0 hallazgos ERROR y sin fugas (51 commits).
- **Límites de esta verificación:** (1) el núcleo no entra en la prueba de falsificación porque necesita su base de datos; lo cubren sus pruebas unitarias (firma de otra cuenta, `sub` distinto de `kid`, HS256, `alg=none`). (2) Los servicios corrieron en modo memoria, sin sus bases. (3) ~~La privada de SA-01 no se monta en ningún contenedor hasta que exista el cliente HTTP del núcleo.~~ **Enmendado el 2026-12-11 (DT-86):** el núcleo ya tiene cliente HTTP hacia C-06 y monta `jwt_sa01_privada`; `montajes_de_claves.sh` lo declara en su tabla. (4) El criterio del plan pedía «roja con HS256»: la prueba nueva no se ejecutó contra el esquema HS256 anterior; se demostró roja con el defecto descrito arriba. (5) **La pila en marcha todavía usa los Quadlet y las imágenes anteriores**: A-1 queda cerrado en el repositorio, y en tu equipo hasta que se reinicien las unidades.

**Consecuencias.**
- **Qué mejora:** un servicio comprometido solo puede firmar como su propia cuenta (C-06 no firma nada; C-05, solo SA-03; C-04, solo SA-02). Se cierra A-1 cuando PL-07 pruebe que un token firmado con la clave de X para `sub` SA-Y da 401.
- **Qué no mejora:** el emisor sigue fijando `pyme`, así que un servicio comprometido puede actuar sobre cualquier PYME **con el alcance de su propia cuenta**. Limitarlo exigiría que C-03 firme una delegación por operación; no se decide aquí. Un token robado sigue valiendo hasta 5 minutos (sin `jti` ni lista de revocación) mientras el tráfico interno vaya en HTTP (DT-08, R-1).
- **`EdDSA` está deprecado por la RFC 9864** en favor de `Ed25519`. Hoy PyJWT no lo ofrece; cuando una versión estable lo admita, se cambia el valor de `alg` en emisores y verificadores a la vez (todos son del proyecto) y se retira `EdDSA`. Queda como deuda menor, a registrar en el registro de deuda.
- **Rotación:** reemplazar el par y reiniciar los contenedores; no hay ventana en la que se acepten dos claves de la misma cuenta [Supuesto]. El procedimiento va en la guía de respuesta a incidentes (DT-42).
- **Cadena de suministro:** `cryptography` incorpora una biblioteca binaria con su propio código criptográfico. Se vigila con Trivy y con el escaneo programado (DT-40).
- **Docs desfasadas:** `apis.md`, `flujo-de-datos.md` y `seguridad-por-diseno.md` se corrigieron el 2026-11-08 (PL-02+).
- mTLS puede sumarse sin cambiar este contrato. En el Sprint 0 la red `app` va en HTTP (D-06); TLS interno sigue como deuda (DT-08).

**Alternativas descartadas.**
- *Mantener HS256 con una clave por cuenta (v1):* deja A-1 abierto; quien verifica puede emitir.
- *HMAC con una clave por pareja llamador-servicio (D-13, opción 2):* no añade dependencia, pero multiplica los secretos y cada verificador sigue pudiendo firmar para esa pareja. Queda como alternativa si no fuera posible añadir `cryptography`.
- *RS256 o ES256:* funcionan, pero con claves más grandes o firmas más lentas y sin ventaja para este caso; Ed25519 tiene claves y firmas pequeñas y es lo que decidió el responsable.
- *mTLS desde el inicio:* más trabajo operativo para el MVP; complementaría la firma, no la sustituye.
- *Llaves de API estáticas:* no expiran ni llevan la PYME.

## Enmienda (DT-97, 2026-12-18): cada `jti` se acepta una sola vez

- **Decisión** (del responsable, 2026-12-18): caché de replay en PostgreSQL, sin mTLS. El núcleo (`aplicaciones/internos/replay.py`) guarda cada `jti` aceptado en `internos_jti_consumido` (clave primaria, con la caducidad del token). Un segundo INSERT del mismo `jti` falla y la petición es 401 `token_de_servicio_rechazado`. Vale entre los dos workers de gunicorn porque la comprueba la base de datos. El `jti` se consume al final, cuando todo lo demás es válido; un `jti` no textual o de más de 64 caracteres es 401.
- **Privilegios:** `svc_django` solo inserta (PL-08/09: el rol de la aplicación no tiene DELETE). La purga de los caducados es `manage.py depurar_jti`, que corre en `infra/scripts/limpiar-tokens.sh` con el rol de migraciones, junto a `flushexpiredtokens` (temporizador diario).
- **Servicios FastAPI:** la lib de seguridad ya consumía cada `jti` en una caché del proceso. Cada servicio corre con un solo proceso de uvicorn, así que esa caché basta; `pruebas/seguridad/servicios_un_proceso.sh` falla si alguien añade workers.
- **Precondición comprobada:** C-04 (`_Base._cab`) y C-05 emiten un token por petición; ningún cliente reutiliza tokens. Las pruebas del núcleo que lo hacían usan ahora `ClienteDeServicio`, que firma un token nuevo en cada llamada.
- **Verificado:** `tests/test_servicios.py` (reenvío 401, dos tokens distintos pasan, `jti` desmesurado o no textual 401, `depurar_jti` borra solo los caducados); `roles_y_migraciones.sh` con `svc_django` (consume, rechaza el reenvío y no puede borrar) y con el rol de migraciones (la purga corre).
- **Riesgo que queda:** un token interceptado y usado **antes** que el legítimo entra, y el legítimo falla. Eso solo lo evita mTLS, que sigue como alternativa.

