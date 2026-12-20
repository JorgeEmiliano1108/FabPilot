# Tareas · plan de deuda técnica 2026-12-18

Plan: `docs/plan.md`. Cada tarea es una rebanada vertical (skill `to-issues`). **AFK**: se puede implementar y fusionar sin intervención. **HITL**: necesita una decisión o una acción del responsable.
Flujo de cada tarea AFK (skill `tdd`): escribir **una** prueba que falle a través de la interfaz pública → implementar lo mínimo → repetir → refactorizar en verde → actualizar la fila en `deuda-tecnica.md` y la evidencia en `calidad/iso25012-25040.md` §3 → commit convencional en español.
Verificación común antes de cada commit: `pruebas/estado_del_backlog.sh` y, si se toca una ruta o un esquema, `pruebas/contratos_congelados.sh`.

## Estado (2026-12-19; auditoría en `docs/auditoria-2026-12-19.md`)

| Tarea | Resultado |
|---|---|
| T-00 | Hecha: guarda de cerradas reubicada con autoprueba; trabajo pendiente en commits |
| T-10 (DT-94) | Hecha: C-10 con cotas, embedding de 1024 valores finitos y hash del servidor; 27 pruebas |
| T-11 (DT-93) | Hecha: transacción única, `FOR UPDATE`, índice único parcial probado contra PostgreSQL real y 409 en la carrera |
| T-15 (DT-42) | Parcial: `SECURITY.md` y guía escritos; falta simulacro y confirmar el canal |
| T-22 (DT-03) | Hecha para `simulador`; DT-03 sigue parcial (mypy y cobertura) |
| T-31 (DT-107) | Hecha: 916 pruebas del núcleo, contrato sin deriva |
| T-40 (DT-105) | Hecha con prueba de widget; sin medición en dispositivo |
| T-01 | Hecha: DT-80 y DT-60 ya estaban al día; DT-77 corregida a 14 scripts |
| T-12 (DT-57) | Hecha: bloqueo en el login del admin y `/api/admin/` solo desde loopback en el proxy |
| T-13 (DT-56) | Hecha: bloqueo por cuenta + IP y tope global por cuenta con evento (decisión del 2026-12-18, ADR 0008 enmendado) |
| T-14 (DT-97) | Hecha: caché de replay de `jti` en PostgreSQL para el núcleo y guarda de un proceso para los servicios (decisión del 2026-12-18, ADR 0006 enmendado) |
| T-16 (DT-68) | Parcial (2026-12-19: `lectura` sin UPDATE ni DELETE para `svc_telemetria`, probado en base nueva; faltan edad máxima y unicidad). Antes: sin hacer: solo `lectura` puede ser de solo inserción (`rechazo_agregado` necesita `UPDATE`); se prueba con roles reales de PostgreSQL. Fila corregida |
| T-17 (DT-69) | Hecha: imagen del núcleo sin `tests/` y contraseñas fuera de `argv`, con dos guardas |
| T-20 (DT-77) | Hecha: `pruebas/lib/comun.sh` en los scripts y `infra/versiones.env` como fuente única, con `versiones_unicas.sh` |
| T-21 (DT-76) | Hecha: una sola fuente generada y la prueba duplicada de P-U06 borrada |
| T-25 (DT-32) | Hecha: `filterwarnings = error` en los servicios y en el núcleo (936 pruebas sin avisos) |
| T-23, T-24 (DT-03) | Hechas: cobertura de ramas con trinquete (nucleo y 5 servicios) y mypy estricto en `dominio/` de los 5 servicios, con control negativo cada una; el hallazgo de mypy quedó como DT-110 |
| T-34 (DT-106) | Hecha: 13 de 13 páginas migradas, lista congelada vacía |
| T-41 (DT-34) | Parcial: matriz de accesibilidad en 320/700/1280 dp y oscuro, 84 de 84 en verde; DT-109 era un falso positivo y se cerró con diagnóstico |
| T-36 (DT-79) | Hecha: nodos con nombre, `_construir` bajo complejidad 10 (ruff C901) y composición tipada en `arranque/composicion.py` |
| T-26 (DT-30, DT-28) | Hecha: los falsos de C-06, C-05 y C-03 se verifican contra `docs/contratos/` y las pruebas de DT-28 usan los adaptadores de memoria |
| T-30 (DT-78), T-33 (DT-80) | Hechas: la configuración del bloqueo se lee al usarla; una sola URL de base de datos |
| T-24 (núcleo) | Parcial: mypy estricto en los 21 módulos del núcleo sin Django; falta el código con Django y DRF (necesita `django-stubs`) |
| T-51 (DT-112) | Hecha: TLS interno estricto con SKI/AKI, `handshake_tls.sh` 6/6 y pila viva sana |
| El resto | Sin empezar |

---

## Fase 0 · Verdad

### T-00 · Reubicar la guarda de cerradas y hacer commit del trabajo pendiente
- **Tipo:** AFK · **Bloqueada por:** —
- **Qué:** en `pruebas/estado_del_backlog.sh`, el bloque «DT-106..» quedó entre el comentario «Autoprueba: declarar DT-84…» y su código. Moverlo antes de ese comentario. Añadir una autoprueba: quitar un ID de la cabecera debe dar `mal`.
- **Aceptación:**
  - [ ] `pruebas/estado_del_backlog.sh` en verde. La autoprueba nueva detecta la discrepancia.
  - [ ] `cd app && flutter test test/arquitectura/capas_test.dart` en verde.
  - [ ] Dos commits: `test(app): barrera de DT-106 contra páginas que importan el repositorio` y `docs(deuda): revisión del 2026-12-18 y guarda de la lista de cerradas`.

### T-01 · Volver a comprobar DT-80, DT-60 y el recuento de DT-77 (hecha: DT-80 y DT-60 ya estaban al día; DT-77 corregida a 14 scripts)
- **Tipo:** AFK · **Bloqueada por:** T-00
- **Qué:** `principal.py:51` ya devuelve `EvaluarMaquina`. Hay que confirmar si queda cableado muerto (`ordenes`, `notificaciones`, `tablero`). La anotación de DT-60 dice que ya hay `timeout=15`. DT-77 cuenta 7 scripts y hay 14. Reescribir las tres filas al estado medido.
- **Aceptación:**
  - [ ] Cada fila cita el archivo y la línea que la demuestran.
  - [ ] Si alguna queda cerrada, aparece en la cabecera y el guardián pasa.

### T-02 · Decidir el versionado de `.scratch/` (DT-31)
- **Tipo:** HITL · **Bloqueada por:** —
- **Decisión:** versionar `.scratch/` o crear un índice versionado (`docs/issue-briefs/INDICE.md`) de las rebanadas vigentes que cita el PRD.
- **Aceptación:**
  - [ ] Decisión escrita en DT-31.
  - [ ] `git ls-files` muestra el índice o `.scratch/`.

---

## Fase 1 · Seguridad de bajo costo (Ola 5)

### T-10 · C-10 rechaza embeddings inválidos con 422 (DT-94)
- **Tipo:** AFK · **Bloqueada por:** T-00
- **Rojo:** prueba de API en `ms-conocimiento`: un embedding de 1023 o 1025 dimensiones, o con `NaN`/`inf`, da **422** problem+json. Hoy se trunca en silencio (`repositorio.py:44`) o da 500.
- **Verde:** validar en el esquema de entrada (Pydantic: longitud exacta y `math.isfinite`), con cotas de tamaño de texto y de lote. El hash lo calcula el servidor, no el cliente.
- **Aceptación:**
  - [ ] Pruebas de 1023, 1025, NaN y texto por encima de la cota: todas dan 422.
  - [ ] El recorte `[:1024]` desaparece.
  - [ ] OpenAPI regenerado (`contratos-servicios.sh`) y `CONGELADOS.md` actualizado.
  - [ ] `pruebas/ejecutar_servicio.sh ms-conocimiento` en verde.

### T-11 · C-10 crea e indexa en una transacción y aprueba con bloqueo (DT-93)
- **Tipo:** AFK · **Bloqueada por:** T-10
- **Rojo:** prueba de integración: si falla la inserción de un fragmento, no queda el documento. Dos aprobaciones concurrentes dan una sola transición.
- **Verde:** una conexión y una transacción por caso de uso, a través de un puerto `UnidadDeTrabajo` (`Protocol`), con `SELECT … FOR UPDATE` al aprobar.
- **Aceptación:**
  - [ ] Las dos pruebas en verde.
  - [ ] Reutilizar un documento actualiza su metadato.

### T-12 · Bloqueo del admin de Django (DT-57)
- **Tipo:** AFK · **Bloqueada por:** T-30
- **Rojo:** con `ADMIN_HABILITADO=true`, el 6.º intento fallido en `/api/admin/login/` da 429 o bloqueo.
- **Verde:** reutilizar el módulo de Bloqueo por intentos en el backend de autenticación del admin.
- **Aceptación:**
  - [ ] Prueba en `nucleo/tests/`.
  - [ ] Evento `seguridad` registrado sin el correo en claro.

### T-13 · El Bloqueo por intentos considera cuenta e IP (DT-56)
- **Tipo:** AFK · **Bloqueada por:** T-30
- **Rojo:** 5 fallos desde la IP A no bloquean el acceso correcto desde la IP B. El mismo patrón repetido emite una alerta de bloqueos repetidos.
- **Aceptación:**
  - [ ] Pruebas de API en verde.
  - [ ] ADR 0008 actualizado (estado y fecha).

### T-14 · Verificador de tokens: cierre de DT-97
- **Tipo:** AFK · **Bloqueada por:** T-00
- **Qué:** comprobar en `libs/seguridad_servicio/` qué falta del criterio. Escribir la prueba de lo que falte. Regenerar las copias con `infra/scripts/generar-seguridad.py`.
- **Aceptación:**
  - [ ] `pruebas/ejecutar_libs.sh` en verde.
  - [ ] La paridad de las cinco copias se comprueba.

### T-15 · `SECURITY.md` y guía de respuesta a incidentes (DT-42)
- **Tipo:** AFK (el canal de reporte lo valida el responsable)
- **Qué:** `SECURITY.md` en la raíz con el canal, el alcance y los plazos. `docs/operacion/respuesta-a-incidentes.md` con cómo aislar una PYME, rotar Podman secrets y rotar las claves SA-0n.
- **Aceptación:**
  - [ ] Cada paso de la guía cita un script existente.
  - [ ] `paridad_ci.sh` no detecta referencias rotas.

### T-16 · `svc_telemetria` solo inserta lecturas y rechazos (DT-68)
- **Tipo:** AFK
- **Rojo:** prueba con el rol `svc_telemetria`: `UPDATE` y `DELETE` sobre `lectura` dan error de permiso. Una marca de tiempo anterior al límite inferior da un rechazo.
- **Aceptación:**
  - [ ] Script de roles actualizado.
  - [ ] Prueba en `pruebas/seguridad/`.

### T-17 · Imagen del núcleo sin `tests/` y detalles de arranque (DT-69)
- **Tipo:** AFK
- **Rojo:** guarda que falla si la imagen final contiene `tests/` (por ejemplo, `podman run … test ! -d tests`).
- **Aceptación:**
  - [ ] `COPY` selectivo o `.containerignore`.
  - [ ] La guarda entra en `ci-local.sh` y en `ci.yml`, y la paridad sigue en verde.

---

## Fase 2 · Verificación

### T-20 · `pruebas/lib/comun.sh` con `ok`, `mal` y el resumen (DT-77)
- **Tipo:** AFK · **Bloqueada por:** T-01
- **Qué:** extraer las funciones repetidas en 14 scripts a un archivo que se carga con `source`.
- **Aceptación:**
  - [ ] Ningún script define `ok()` ni `mal()`.
  - [ ] Todos los scripts tocados dan la misma salida y el mismo código de salida (antes/después).

### T-21 · Prueba de arquitectura compartida para los servicios (DT-76)
- **Tipo:** AFK
- **Qué:** las tres copias de `test_arquitectura.py` pasan a un módulo con parámetros (el paquete), en `libs/` o en `pruebas/`. P-U06 se prueba una sola vez.
- **Aceptación:**
  - [ ] Control negativo: un import prohibido inyectado falla en los tres servicios.
  - [ ] Cada servicio sigue en verde.

### T-22 · import-linter en `simulador` (DT-03, parte 1)
- **Tipo:** AFK
- **Aceptación:**
  - [ ] `[tool.importlinter]` en `simulador/pyproject.toml`, con un contrato que se rompe con un import prohibido (control negativo).
  - [ ] El contrato corre en `ejecutar_arquitectura.sh`.

### T-23 · Cobertura con trinquete (DT-03, parte 2)
- **Tipo:** AFK
- **Qué:** medir la cobertura de hoy por paquete y fijar `fail_under` en la cifra medida menos 1, en cada `pyproject.toml`.
- **Aceptación:**
  - [x] Cifras registradas en `iso25012-25040.md` §3.
  - [x] Borrar una prueba hace bajar la cobertura por debajo del umbral y el harness falla.

### T-24 · mypy gradual en `dominio/` (DT-03, parte 3)
- **Tipo:** AFK · **Bloqueada por:** T-23
- **Qué:** mypy con `strict` solo en `*/dominio/`, y la ampliación por PR. Ampliar ruff a un conjunto de reglas decidido por escrito (cabecera de `pruebas/lint.sh`).
- **Aceptación:**
  - [x] mypy en verde en los cinco paquetes.
  - [x] La regla se documenta en DT-03.

### T-25 · Pruebas sin avisos (DT-32)
- **Tipo:** AFK
- **Aceptación:**
  - [ ] Claves HMAC de prueba de 32 bytes o más.
  - [ ] Los avisos esperados se filtran con una justificación en `pyproject.toml`.
  - [ ] `-W error` en verde.

### T-26 · Los falsos de contrato se validan contra `docs/contratos/` (DT-30, luego DT-28)
- **Tipo:** AFK · **Bloqueada por:** T-21
- **Rojo:** una prueba compara rutas, parámetros y respuestas del falso de C-06 con el OpenAPI congelado. Hoy no existe.
- **Aceptación:**
  - [x] Los falsos de C-06, C-05 y C-03 se verifican.
  - [x] Las pruebas de DT-28 pasan a usar los adaptadores de memoria que ya cumplen el contrato.

---

## Fase 3 · Profundización de arquitectura

### T-30 · La configuración del Bloqueo por intentos se inyecta (DT-78)
- **Tipo:** AFK · **Bloqueada por:** T-00
- **Rojo:** una prueba cambia `MAX_FALLIDOS` por configuración sin recargar el módulo.
- **Verde:** leer `LOGIN_MAX_FALLIDOS` y `LOGIN_BLOQUEO_MINUTOS` al construir, no al importar.
- **Aceptación:**
  - [x] Las pruebas de `test_autenticacion.py` siguen en verde.
  - [x] DT-78 cerrada si no queda nada más en su criterio.

### T-31 · Separar `internos/vistas.py` por costura (DT-107)
- **Tipo:** AFK · **Bloqueada por:** T-00
- **Qué:** `outbox.py` (Diagnóstico persistido, ADR 0043), `herramientas.py` (T-0n de C-04), `catalogo.py` (componentes, repuestos y personas) y `borradores.py`. Las vistas siguen siendo finas y los servicios de dominio no cambian.
- **Aceptación:**
  - [ ] `pruebas/contratos_congelados.sh` sin deriva.
  - [ ] La matriz de denegación y `pruebas/ejecutar_nucleo.sh` en verde.
  - [ ] Ningún módulo tiene más de 300 líneas (`diagnosticos.py`: 284; separar el outbox del resultado queda como mejora).
  - [ ] Un contrato de import-linter impide que `herramientas` importe `outbox`.

### T-32 · Errores de dominio en los puertos de salida (DT-27)
- **Tipo:** AFK · **Bloqueada por:** T-21
- **Rojo:** un contrato de import-linter o una prueba TL-4 falla porque `httpx` o `IntegrityError` aparecen en la firma o en las excepciones que propaga el dominio.
- **Verde:** cada adaptador traduce esas excepciones a errores de dominio (`ServicioNoDisponible`, `Conflicto`).
- **Aceptación:**
  - [ ] Pruebas de adaptador que demuestran la traducción.
  - [ ] Las pruebas de dominio no importan `httpx`.

### T-33 · Cableado muerto restante (DT-80)
- **Tipo:** AFK · **Bloqueada por:** T-01
- **Aceptación:**
  - [x] Según lo medido en T-01: eliminar o conectar cada pieza, con prueba de arranque.
  - [x] La fila queda cerrada o reescrita.

### T-34 · Migrar páginas a providers, una función por commit (DT-106)
- **Tipo:** AFK · **Bloqueada por:** T-00
- **Orden sugerido:** `notificaciones` → `historial` → `bitacora` → `borradores` → `informe` → `alerta` → resto. De menor a mayor riesgo.
- **Por función:** crear un provider en `funciones/<f>/presentacion/`, que la página lo use y quitar la entrada de `paginasConRepositorio`.
- **Aceptación (cada commit):**
  - [ ] `capas_test.dart` en verde.
  - [ ] La prueba de widget y los goldens de la función no cambian.
  - [ ] `flutter analyze` sin avisos.

### T-35 · Partir archivos grandes al tocarlos (DT-108)
- **Tipo:** AFK · **Bloqueada por:** T-34 (de la misma función)
- **Aceptación:**
  - [ ] Organismos del catálogo `ui/` y modelos por función.
  - [ ] Los goldens no cambian.
  - [ ] Ningún archivo tocado supera 400 líneas.

### T-36 · Grafo de ms-agentes legible (DT-79)
- **Tipo:** AFK · **Bloqueada por:** T-32
- **Aceptación:**
  - [x] `_construir` con complejidad ciclomática menor que 10 y nodos con nombre, probables uno a uno.
  - [x] Las pruebas de `test_grafo.py` sin cambio.

---

## Fase 4 · Capacidad de interacción

### T-40 · Primer frame sin esperar a la red (DT-105)
- **Tipo:** AFK
- **Rojo:** prueba de widget con un servicio de restauración que nunca responde. El primer frame pinta el estado de carga.
- **Verde:** `runApp` inmediato. La restauración corre en un provider asíncrono y la navegación reacciona a su resultado.
- **Aceptación:**
  - [ ] La prueba en verde.
  - [ ] La medición en el moto g52 queda registrada (antes: 3 476 ms).

### T-41 · Matriz de accesibilidad en 320/700/1280 dp y tema oscuro (DT-34, parte automatizable)
- **Tipo:** AFK
- **Aceptación:**
  - [ ] `meetsGuideline` (contraste, objetivo táctil y etiqueta) en los 4 anchos × 2 temas × texto ×1/×2, en verde, o hallazgos registrados como filas nuevas.

### T-42 · Revisión con daltonismo y TalkBack (DT-53, DT-34)
- **Tipo:** HITL
- **Aceptación:**
  - [ ] Capturas con simulación de daltonismo de los iconos de riesgo.
  - [ ] Recorrido con TalkBack de P3 y P5 documentado en `docs/calidad/`.

### T-43 · Organismos de P2–P8 (DT-43)
- **Tipo:** AFK · **Bloqueada por:** T-34
- **Aceptación:**
  - [ ] Los organismos se extraen al tocar cada pantalla, con golden propio.

---

## Fase 5 · Dependiente del responsable (HITL)

| Tarea | Deuda | Qué desbloquea al responsable |
|---|---|---|
| T-50 | DT-01, DT-40, DT-55 | Publicar `main` y lanzar una corrida completa en GitHub en verde (con la programada) |
| T-51 | DT-09, DT-45, DT-07 | Reconstruir las imágenes con TLS interno, fijar los digests nuevos y correr `smoke_test.sh` en la pila viva |
| T-52 | DT-83 | Rotar la clave NIM en una ventana acordada |
| T-53 | DT-85 | Vigilar un parche upstream de orjson y decidir si se retira el adaptador local |
| T-54 | DT-12, ~~DT-37~~ | Decidir D-01…D-08 (la atomicidad del lote ya está decidida y probada, DT-37) |
| T-55 | DT-48 | Decidir D-19 (443 u 8443) |
| T-56 | DT-87, DT-21 | Dar una fuente o aceptar como supuesto el intervalo de 180 días y los topes numéricos |
| T-57 | DT-39, DT-10 | Simulacro de restauración y medición de consumo en el equipo de destino |
| T-58 | DT-35, DT-20 | Sesión de usabilidad con técnicos (P-E01…P-E03), con el protocolo de `docs/calidad/` |

---

## Orden de ejecución propuesto

1. T-00 → T-01 (y T-02 en paralelo, con el responsable).
2. T-30 → T-12, T-13. En paralelo: T-10 → T-11, T-14, T-15, T-16, T-17.
3. T-20, T-21, T-22, T-23 → T-24, T-25, T-26.
4. T-31, T-32 → T-36, T-33, T-34 → T-35, T-43.
5. T-40, T-41. T-42 y la Fase 5 según la agenda del responsable.
