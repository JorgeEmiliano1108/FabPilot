# Formatos y metadatos comunes: contratos generados, UUID, UTC, errores RFC 9457 y procedencia

Estado: aceptada el 2026-11-09 (decisión D-22: el responsable aprobó el plan que la incluye)

**Alcance en v0.1.0.** `Borrador` y `Aprobacion` adoptan la clave entera y los metadatos mínimos (PL-12). El formato de errores RFC 9457 y el cambio de zona horaria a UTC siguen en v0.1.1 (DT-22): hasta entonces los errores del núcleo usan `{"detalle"}`. Implementado en S3 (2026-11-09): los metadatos viven en `nucleo/nucleo_comun/metadatos.py` y los heredan `Borrador` y `Aprobacion`; `creado_por` es texto (el id del usuario, la cuenta de servicio o el id del dispositivo, según `creado_por_tipo`). **2026-12-12:** el contrato HTTP de Borrador ya los publica, con la Aprobación anidada y claves enteras (`pyme`, `id`). El mismo día se implementó el resto del alcance de v0.1.0: `application/problem+json` en núcleo, servicios y app, fechas en UTC con `Z` (C-03 con `TIME_ZONE=UTC` y las respuestas de los servicios con `FechaUTC`) y el tipo de medio declarado en los contratos (DT-22 cerrada).

**Principios.** TL-5 (Rapaport §17.5 y §17.6.2, PDF 925 y 930: la decisión es conjunta y la desconfianza viene del criterio, los casos, el programa y los datos de entrada; por eso cada alerta y cada diagnóstico guardan su procedencia), TL-4 (los puertos no dejan pasar tipos de la tecnología) y TG-3 (el ORM solo vive en el adaptador). **Sin respaldo en los libros:** los libros de las fuentes no tratan formatos de intercambio, identificadores, zonas horarias ni formato de errores. Esas elecciones son una propuesta del proyecto, justificadas aquí por las normas verificadas y por el código. TL-5 respalda *que* se guarde la procedencia, no los nombres de campo.

**Contexto.** Hoy cuatro servicios hablan entre sí y con la app, y cada uno decidió por su cuenta. Verificado en el repo el 2026-11-02:
- Los errores son `{"detalle": "..."}` en los cuatro servicios (con `campos` en el 422). `detalle` aparece en 9 archivos de código (3 de C-03, uno por cada microservicio y 3 de la app) y en 6 archivos de pruebas.
- C-03 emite fechas con el offset de México (`2026-11-02T12:00:00-06:00`, por `TIME_ZONE = "America/Mexico_City"`). C-06 devuelve la zona que recibe. La app ya envía UTC (`toUtc().toIso8601String()`). El servidor no tiene hoy ninguna lógica que dependa de la zona local.
- Los contratos ya salen de los esquemas: `drf-spectacular` para C-03 (OpenAPI 3.0.3) y `openapi()` de FastAPI para los otros tres (3.1.0), volcados a `docs/contratos/`.
- El único UUID es `Paro.uuid_cliente` (`uuid.uuid4`, RF-13). Los demás identificadores son enteros, con etiquetas citables (`L-20481`, `P-318`) derivadas de ellos.

**Estándares verificados** (fuente y fecha de consulta: 2026-11-02):

| Estándar | Qué se verificó | Estado |
|---|---|---|
| RFC 9457, *Problem Details for HTTP APIs* (rfc-editor.org/info/rfc9457) | Julio de 2023, Proposed Standard, obsoleta la RFC 7807. Tipo de medio `application/problem+json`. Miembros `type`, `title`, `status`, `detail` e `instance`, todos opcionales; sin `type` se asume `about:blank`. Pide no exponer volcados de pila ni detalles de implementación. | Verificado |
| RFC 3339, *Date and Time on the Internet: Timestamps* (rfc-editor.org/rfc/rfc3339) | Julio de 2002, Proposed Standard, actualizada por la RFC 9557. Una hora UTC se escribe con el sufijo `Z`; también admite offsets numéricos (`-08:00`). | Verificado |
| RFC 9562, *UUIDs* (rfc-editor.org/info/rfc9562) | Proposed Standard, obsoleta la RFC 4122. Define las versiones 1 a 8; v4 es aleatorio y v7 está basado en el tiempo Unix; recomienda v7 para sistemas sin UUIDv1 heredado. **La fecha exacta de publicación no se verificó** (solo consta el copyright de 2024). | Verificado, salvo la fecha |
| ISO 8601-1 | La página de ISO respondió 403. **No se pudo verificar** título, edición ni estado. | **[Supuesto]** |
| OpenAPI | La especificación vigente es la 3.2.1 (10 de septiembre de 2026, según spec.openapis.org). Los generadores del repo emiten 3.0.3 y 3.1.0. | Verificado |
| `uuid.uuid7()` en Python 3.14 | Ejecutado en el contenedor de pruebas: Python 3.14.10 lo ofrece. | Verificado |
| UUIDv7 en el paquete `uuid` de Dart | No se comprobó. | **[Supuesto]** |

**Decisión.**
1. **Contratos.** Los contratos de cada servicio se generan de sus esquemas (Pydantic en FastAPI, serializadores en DRF) y se vuelcan a `docs/contratos/`; no se escriben a mano. La versión de OpenAPI la fija cada generador y no se unifica aquí.
2. **Identificadores.** UUID **solo** para los registros que nacen en el dispositivo (RF-13), generado en el teléfono. **Versión 4** *(decisión que tomó el redactor sin consultar; ver Alternativas)*. El resto conserva su clave entera y sus etiquetas citables.
3. **Fechas y horas.** Toda la API (C-03, C-04, C-05, C-06) usa el formato de marca de tiempo de la RFC 3339 **en UTC con sufijo `Z`**. La zona del usuario se aplica solo al mostrar en la app. La correspondencia con ISO 8601 es [Supuesto].
4. **Errores.** Un solo formato en todos los servicios: `application/problem+json` (RFC 9457) con `status`, `title` y `detail`. No se define `type` (queda `about:blank`) ni `instance`. El 422 añade `campos` como miembro de extensión. `detail` guía al cliente para corregir y nunca contiene datos internos, trazas ni códigos propios (A10:2025). Se reemplaza `detalle` en un solo cambio.
5. **Metadatos mínimos de todo registro de operación** (paro, lectura, alerta, diagnóstico, borrador, aprobación): `pyme`, `creado_por_tipo` (`persona` | `cuenta_de_servicio` | `dispositivo`), `creado_por` y `creado_en`. No hay columna `origen`: «agente» y «modelo» se distinguen por la cuenta (SA-02 agentes, SA-03 predicción; Matriz §6.2). Las tablas que ya existen conservan sus nombres (`registrado_por`, `received_at`, `captured_at`, `creado`, `actor_tipo`, `cuenta_servicio`); este ADR no renombra nada. La Matriz §3.3 fija `captured_at` y `received_at`, y prevalece.
6. **Procedencia (TL-5)**, con nombres propuestos y mínimos:
   - **Alerta** (la crea C-05 con SA-03): `modelo_version`, `huella_datos` (ver ADR 0015), `umbral` (el usado en ese cálculo, no el vigente de la máquina) y `lecturas_ids` (etiquetas `L-…`).
   - **Diagnóstico** (lo crea C-04 con SA-02): `evidencia` (etiquetas `L-…` y `P-…`, nombre que ya usa el dominio), `modelo_lenguaje`, `modelo_lenguaje_version`, `traza_id` (ID de la traza en LangSmith, nombre que ya usa la bitácora) y `estado` (`completo` | `incompleto` | `sin_evidencia_suficiente`, los valores que ya tiene `EstadoDiagnostico`).
   - El registro de predicciones del ADR 0015 usa los mismos nombres para modelo, huella, umbral y lecturas.

**Consecuencias.**
- **Tareas que genera este ADR (no se hacen aquí):** reemplazar `detalle` por problem+json en 9 archivos de código y 6 de pruebas, incluida la app; que C-03 emita UTC (`TIME_ZONE` o un campo de serializador, con el efecto en el admin de Django); y que los esquemas de error de los contratos declaren `application/problem+json`.
- Los campos de procedencia se crean con los modelos de Alerta y Diagnóstico (DT-18), que aún no existen.
- `modelo_lenguaje` queda sin valor definido mientras D-05 siga abierta.
- **Pregunta abierta, no decidida aquí:** el tablero (MTBF, MTTR) cortará por día en alguna zona. Si se usa la de cada PYME, hace falta guardarla; hoy no existe.
- Los objetos de error HTTP no deben cruzar los puertos (TL-4). Hoy `raise_for_status()` deja pasar `httpx.HTTPStatusError`, y no lo detecta ninguna regla porque no es una importación.
- Quien lea `creado_por_tipo` en una tabla de un solo tipo de creador (por ejemplo, `Paro`, siempre una persona) verá una columna redundante. Se mantiene por uniformidad; si se prefiere el mínimo absoluto, puede omitirse donde solo hay un tipo posible.

**Alternativas descartadas.**
- *Errores: mantener `{"detalle"}`.* Ya es único y no filtra datos, pero deja de lado el estándar y su tipo de medio.
- *Errores: problem+json con `detalle` en transición.* Dos formas del mismo dato y sin fecha para retirar la vieja.
- *Fechas: offset de la PYME en C-03.* El offset cambia con el horario de verano y los clientes tendrían que normalizar dos estilos.
- *UUID versión 7.* La RFC 9562 la recomienda para sistemas nuevos y Python 3.14 la ofrece, pero aquí el UUID es una clave de idempotencia (RF-13), no una clave de orden; v4 es lo que ya usa el código, y el soporte de v7 en Dart es [Supuesto].
- *Columna `origen` con cuatro valores (humano, agente, modelo, dispositivo).* Explícita, pero redundante con la cuenta y añade un valor que no está en la lista original.
- *Solo humano, agente y dispositivo.* C-05 contaría como «agente» y se mezclaría un modelo de ML con el Asistente de IA que el glosario reserva a AG-01 a AG-04.
