# Matriz de trazabilidad del MVP (software-first): mantenimiento predictivo multiagente para PYMES

| Campo | Valor |
|---|---|
| Versión | 0.2 |
| Fecha | 27 oct 2026 |
| Autor | Emiliano |
| Estado | Borrador para validación. Es la **fuente de mayor autoridad** del proyecto (orden: Matriz → Protocolo v0.2 → Plan de desarrollo) |
| Reemplaza | v0.1 (18 oct 2026) |

**Qué cambió respecto a la v0.1.** Todo lo nuevo está marcado **[propuesto]** y viene del Protocolo v0.2 y del Plan de desarrollo Scrum/ISO 25000. No se modificó ningún requisito, componente, rol ni prueba ya existente, salvo que se les agregó la columna ISO/IEC 25010.

| Cambio | Dónde |
|---|---|
| Requisito RF-13: registro de paros sin conexión en Android [implementado en Ola 4] | 3.1, 3.3, 4.1 |
| Decisiones D-09, D-10 y D-11 [propuesto] | 7 |
| Columna de característica ISO/IEC 25010 en la trazabilidad | 4.1 |
| Pruebas nuevas P-U07, P-U08, P-I05, P-E03 y P-S14 [propuesto] | 4.2 |
| Requisito → historia de usuario → requisito de calidad (CQ) | 4.3 |
| Controles MASVS y OWASP ajustados a la base local cifrada | 5 |
| Acción «Registrar un paro sin conexión» en la tabla de roles; datos locales en la app | 6.1, 6.5 |
| Brechas conocidas | 8 |

---

> **Cambio de alcance (ADR 0069, 2026-12-26).** El producto deja de proponer compras: se retiran los borradores de orden, su aprobación, el pago de prueba, el límite de monto, el catálogo de repuestos y las herramientas T-04 y T-05. En su lugar, RF-19 estima la próxima revisión de cada Máquina y el costo aproximado de su paro. Las filas marcadas **[retirado, ADR 0069]** y las menciones a borradores u órdenes en las secciones anteriores quedan como registro histórico; los datos ya guardados no se borran. Esta nota manda sobre ellas.

## 1. Alcance del MVP y convenciones

El MVP valida, solo con software y sin hardware propio, un flujo completo: lectura de condición → alerta → diagnóstico por agentes → borrador de orden de repuesto → aprobación humana → indicadores. Cada requisito de este documento se rastrea hasta un objetivo, un componente, un control de seguridad, un rol con permisos mínimos y una prueba.

### 1.1. Objetivos del MVP

| ID | Objetivo | Indicador que lo mide |
|---|---|---|
| O-01 | Detectar riesgo de falla antes del paro | Alertas confirmadas ÷ alertas emitidas (precisión de alertas) |
| O-02 | Registrar el downtime de forma consistente | Horas de paro no planificado por máquina por mes, MTBF, MTTR y disponibilidad |
| O-03 | Acortar el tiempo entre alerta y repuesto disponible | Días desde la alerta hasta la recepción del repuesto |
| O-04 | Automatizar la preparación de compras sin ceder el control del gasto | % de borradores de orden aprobados sin edición |
| O-05 | Operar con seguridad verificable | Hallazgos críticos o altos abiertos en pruebas de seguridad = 0 al liberar |

### 1.2. Qué entra y qué no

| Entra en el MVP | Fuera del MVP |
|---|---|
| App Flutter para Android y web | iOS y escritorio |
| Lecturas de un simulador IoT y carga de CSV | Sensores físicos propios y gateways de planta |
| Registro manual de paros con inicio, fin y tipo | Integración automática con PLC o SCADA |
| Registro de paros sin conexión en Android, con base local cifrada [propuesto] | Persistencia de datos operativos en la app web (D-09) [propuesto] |
| Detección de anomalías con modelos clásicos de ML | Entrenamiento de modelos de aprendizaje profundo |
| Multiagente (LangGraph) que propone diagnóstico y borrador de orden | Agente que aprueba, envía o paga una orden |
| Aprobación humana de toda orden | Contrato inteligente, escrow y pagos reales |
| Varias PYMES aisladas entre sí (multiempresa) | Integración con ERP de terceros |
| | Edición sin conexión de órdenes, borradores o aprobaciones (D-10) [propuesto] |

La compra autónoma de punta a punta y el escrow del documento del proyecto quedan fuera a propósito: el agente prepara la orden, una persona la aprueba (ver D-01 en la sección 7).

### 1.3. Convenciones para evitar ambigüedades

| Prefijo | Significa | Ejemplo |
|---|---|---|
| O | Objetivo del MVP | O-03 |
| RF / RNF | Requisito funcional / no funcional | RF-07, RNF-02 |
| C | Componente o servicio desplegable | C-04 ms-agentes |
| AG / T | Agente / herramienta (tool) de un agente | AG-03, T-05 |
| R / SA | Rol humano / cuenta de servicio | R-04, SA-04 |
| P | Prueba (U unitaria, I integración, E extremo a extremo, S seguridad, A evaluación de agente) | P-S03 |
| D | Decisión | D-01 |
| HU | Historia de usuario del Product Backlog (Plan de desarrollo) | HU-04 |
| CQ | Requisito de calidad con medida y umbral (Plan de desarrollo) | CQ-04 |
| CV | Criterio de verificación técnica (Protocolo v0.2, Tabla 7) | CV9 |
| [propuesto] | Elemento nuevo que aún no ha sido validado por el equipo | RF-13 |
| [meta propuesta] | Valor de partida sin medición previa | 60 s |

Los controles de seguridad usan los códigos oficiales de OWASP (A01:2025, API1:2023, LLM06:2025, MASVS-AUTH). «DEBE» indica obligatorio para liberar el MVP; «PUEDE», opcional.

### 1.4. Términos con un solo significado

| Término | Definición en este MVP |
|---|---|
| Software-first | Todo el valor se entrega con software; los datos de condición vienen de un simulador o de CSV, no de hardware propio |
| Paro no planificado | Tiempo en que una máquina programada para producir está detenida por una falla que no estaba en el programa del día anterior; tiene inicio y fin registrados |
| Alerta | Registro creado por ms-predicción cuando el puntaje de riesgo de una máquina supera su umbral configurado |
| Borrador de orden | Orden de compra creada por el agente de abastecimiento en estado «borrador»; no tiene efecto fuera del sistema |
| Orden aprobada | Borrador que un Técnico (R-04) aprobó; su envío al proveedor es manual en el MVP |
| Intervención humana | Que una persona edite, rechace o cree a mano una orden; aprobar sin cambios no cuenta como intervención para el indicador de O-04 |
| captured_at / received_at [propuesto] | Hora del dispositivo al registrar el paro / hora del servidor al recibirlo. El downtime se calcula con captured_at |
| Marco de calidad declarado [propuesto] | Uso de ISO/IEC 25010 para ordenar y medir criterios, sin afirmar conformidad ni certificación (D-11) |

---

## 2. Arquitectura de referencia

La arquitectura es híbrida: Django es el núcleo y el BFF de la app, y tres microservicios FastAPI hexagonales hacen la ingesta, la predicción y la orquestación de agentes. Solo el proxy recibe tráfico de fuera, y solo ms-agentes sale a internet.

```mermaid
flowchart TB
  U["Usuarios R-04"] --> C01["L1 · C-01 App Flutter<br/>Android (BD local cifrada) y web"]
  C09["C-09 Simulador IoT"] -->|/ingesta| C02
  C01 -->|/api| C02["L2 · C-02 Proxy inverso"]
  C02 --> C03["L3 · C-03 Django + DRF (núcleo y BFF)"]
  C02 --> C06
  C03 --> C07[("L5 · C-07 BD núcleo")]
  C03 --> C04["L4 · C-04 ms-agentes<br/>LangGraph"]
  C05["L4 · C-05 ms-predicción"] -->|alertas, endpoint interno| C03
  C03 --> C06["L4 · C-06 ms-telemetría"]
  C05 --> C06
  C06 --> C08[("L5 · C-08 BD telemetría")]
  C04 -->|API de C-03, C-05, C-06| C03
  C04 --> E01["E-01 Proveedor LLM"]
  C04 --> E02["E-02 TrazadorEnLog (local)"]
```

*Leyenda: las flechas van de quien llama a quien responde. Los agentes (C-04) usan las API de C-03, C-05 y C-06 por sus herramientas T-01 a T-05; no tocan bases de datos.*

Flutter nunca llama a un microservicio directo: todo pasa por Django (/api); el simulador solo llega a la ingesta (/ingesta). Los agentes no tocan bases de datos: leen y crean borradores solo por las API de C-03, C-05 y C-06.

### 2.1. Capas y componentes

| ID | Componente | Capa | Tecnología | Responsabilidad única |
|---|---|---|---|---|
| C-01 | App | L1 Presentación | Flutter. En Android, base local cifrada con Drift (D-09) [propuesto] | Mostrar datos y capturar acciones; no decide permisos. En Android guarda los paros registrados sin conexión |
| C-02 | Proxy inverso | L2 Borde | Nginx (ADR 0004, cierra D-04) | TLS, límite de peticiones y rutas /api e /ingesta |
| C-03 | Núcleo y BFF | L3 Aplicación | Django + Python | Usuarios, roles, PYMES, máquinas, paros, catálogo, órdenes, aprobaciones, bitácora y API para Flutter |
| C-04 | ms-agentes | L4 Servicios de dominio | FastAPI + LangGraph + LangChain + TrazadorEnLog | Ejecutar el grafo multiagente de diagnóstico y abastecimiento |
| C-05 | ms-predicción | L4 Servicios de dominio | FastAPI + Python (ML clásico) | Calcular el riesgo por máquina y crear alertas |
| C-06 | ms-telemetría | L4 Servicios de dominio | FastAPI + Python | Recibir, validar, guardar y servir lecturas |
| C-07 | BD núcleo | L5 Datos | PostgreSQL (D-03) | Datos de C-03; solo C-03 se conecta |
| C-08 | BD telemetría | L5 Datos | PostgreSQL (D-03) | Lecturas; solo C-06 se conecta |
| C-09 | Simulador IoT | Externo a la planta | Python | Generar lecturas sintéticas por dispositivo |
| E-01 | Proveedor LLM | Externo | Por decidir (D-05) | Modelo de lenguaje para los agentes |
| E-02 | TrazadorEnLog | Interno | logging JSON | Trazas y evaluaciones de los agentes; LangSmith fuera de producción (§9.3) |
| C-10 | ms-conocimiento | L4/L5 Datos | FastAPI + psycopg + pgvector local (ADR 0044/0049) | Buscar Fragmentos aprobados por PYME, marca y modelo; indexar Manuales aprobados |
| C-11 | ms-ingesta | L4 Servicios de dominio | FastAPI + httpx, sin base y con salida acotada (ADR 0050) | Extraer Markdown de una URL permitida, con `robots.txt`, hash y procedencia; C-03 decide la aprobación |
| E-03 | **[retirado, ADR 0069]** Stripe sandbox | Externo | Checkout hospedado (ADR 0046) | Intención de pago solo tras aprobación humana; sin dinero real (post-MVP, F5) |

L0 Infraestructura: todos los componentes C-02 a C-09 corren como contenedores Podman (sección 6.4).

### 2.2. Agentes del grafo (C-04)

| ID | Agente | Hace | Herramientas |
|---|---|---|---|
| AG-01 | Supervisor | Recibe la alerta y decide el siguiente agente; termina el grafo | Ninguna |
| AG-02 | Monitor | Resume las lecturas recientes de la máquina | T-01 |
| AG-03 | Diagnóstico | Propone causa probable y acción, citando datos | T-02, T-03 |
| AG-04 | **[retirado, ADR 0069]** Abastecimiento | Elige un repuesto del catálogo y crea el borrador de orden | T-04, T-05 |

### 2.3. Estructura hexagonal obligatoria (C-04, C-05, C-06)

| Carpeta | Contiene | Puede importar |
|---|---|---|
| dominio | Entidades, reglas y casos de uso | Solo la biblioteca estándar de Python y Pydantic |
| puertos | Interfaces de entrada y salida (repositorios, clientes, LLM) | dominio |
| adaptadores/entrada | Rutas FastAPI | dominio, puertos |
| adaptadores/salida | Base de datos, clientes HTTP, LangChain, TrazadorEnLog | dominio, puertos |
| arranque | Inyección de dependencias y configuración | Todo lo anterior |

En C-04, el grafo de LangGraph es un caso de uso del dominio que recibe las herramientas por sus puertos, así que cambiar de proveedor LLM no toca el dominio.

---

## 3. Requisitos del MVP

Son 12 requisitos funcionales aprobados, 4 propuestos (RF-13, RF-18, RF-19 y RF-24) y 9 no funcionales; cada uno tiene un criterio de aceptación que se puede probar. `RF-20` identifica la bitácora técnica y `RF-24` el costo estimado (antes RF-20). RF-10 se reabrió en Ola 4 como tablero de indicadores (ADR 0059); RF-25 (O-01…O-04) sigue fuera. Los valores marcados [meta propuesta] son puntos de partida a confirmar, no compromisos. **RF-06, CQ-03 y RF-04 aplican solo a Máquinas en Modo Predictivo (ADR 0062):** una PYME sin sensores usa Modo Básico y no se le exige puntaje de riesgo.

### 3.1. Requisitos funcionales

| ID | El sistema DEBE | Criterio de aceptación |
|---|---|---|
| RF-01 | Autenticar usuarios con correo y contraseña y emitir un token de acceso de vida corta | Token de acceso de 15 min y de refresco de 8 h [meta propuesta]; tras 5 intentos fallidos la cuenta se bloquea 15 min [meta propuesta] |
| RF-02 | Aislar los datos de cada PYME (multiempresa) | Un usuario de la PYME A recibe 404 al pedir cualquier recurso de la PYME B |
| RF-03 | Registrar máquinas (con su fecha de compra y, si se sabe, el costo por hora de paro), componentes y el umbral de riesgo de cada máquina | No se puede guardar una máquina sin PYME y nombre; si se envía umbral, debe estar entre 0 y 1; si se omite, el servidor aplica 0.70 (ADR 0062) |
| RF-04 | Recibir lecturas de condición del simulador o de un CSV, con un token por dispositivo | Lectura fuera de esquema → respuesta 422 y registro del rechazo; token de otro dispositivo → 403. Lectura de más de 30 días → 422 y registro; reenviar la misma no la duplica; mismo instante y máquina con otros valores → 409 |
| RF-05 | Registrar paros con inicio, fin, tipo (planificado / no planificado) y causa | Rechaza fin anterior al inicio; un paro sin fin aparece como abierto. Tras cerrarlo, el Historial lo muestra cerrado sin recargar manualmente |
| RF-06 | Calcular un puntaje de riesgo por máquina y crear una alerta cuando supera el umbral | Puntaje calculado cada 15 min [meta propuesta]; alerta creada como máximo 60 s después del cálculo [meta propuesta]. Solo para Máquinas en Modo Predictivo; sin Lecturas no hay puntaje (ADR 0062) |
| RF-07 | Generar un diagnóstico por agentes al crearse una alerta | Cada diagnóstico cita los IDs de las lecturas y paros usados; sin datos suficientes responde «sin evidencia suficiente» |
| RF-08 | **[retirado, ADR 0069]** Proponer un repuesto del catálogo y crear un borrador de orden | Solo referencia repuestos existentes en el catálogo de esa PYME; si el monto supera el límite de la PYME, no crea el borrador y avisa |
| RF-09 | **[retirado, ADR 0069]** Permitir aprobar, editar o rechazar borradores solo al Técnico (R-04, ADR 0065) | Ninguna orden pasa a «aprobada» sin un usuario humano autenticado; se registra quién y cuándo |
| RF-10 (reabierto en Ola 4) | Mostrar el tablero de indicadores por máquina y por mes | Los valores coinciden con un cálculo manual sobre un conjunto de datos de prueba |
| RF-11 | Guardar una bitácora de auditoría de acciones humanas y de agentes | Solo admite inserciones; cada acción de agente guarda el ID de su ejecución en el registro local (TrazadorEnLog) |
| RF-12 | Notificar dentro de la app alertas nuevas y mantenimientos sugeridos | La notificación llega solo a usuarios de la misma PYME con un rol que pueda actuar |
| RF-13 [propuesto] | Permitir a R-04, solo en Android, registrar paros sin conexión, guardarlos en la base local cifrada y enviarlos al reconectar | Un paro registrado sin conexión se guarda en el teléfono, se envía al reconectar y el servidor no crea duplicados aunque el mismo lote se reenvíe dos veces; se conservan captured_at y received_at (CV9) |
| RF-18 [propuesto] | Permitir al Técnico importar el historial de paros desde un archivo CSV (línea base C0 del Protocolo) | Vista previa antes de confirmar; filas inválidas rechazadas con su motivo; reimportar el mismo archivo no duplica; la PYME sale del token, nunca del archivo; una entrada de bitácora por carga |
| RF-19 [propuesto] | Estimar la próxima revisión de cada Máquina y el costo aproximado de su paro, y avisar cuando llega la fecha (ADR 0069) | Fecha y costo coinciden con un cálculo manual; si falta un dato se dice cuál y no se inventa; sin modelo de lenguaje; no crea alertas predictivas |
| RF-24 [propuesto] | Mostrar el costo estimado de cada paro = horas de paro × costo por hora capturado por la PYME (D-18) | Igual al cálculo manual sobre datos de prueba; se muestra con su fórmula y como estimación |
| RF-26 [propuesto] | Consultar el catálogo de la PYME en la pestaña de administración | Solo R-04 ve la pestaña; Componentes y Repuestos son los de su PYME (P-U15, P-E05) |
| RF-27 [propuesto] | Crear un registro en el catálogo desde la pestaña de administración | El registro aparece en la lista y deja una entrada en la Bitácora; R-05 recibe 403 del servidor (P-U15) |
| RF-28 [propuesto] | Editar un registro del catálogo desde la pestaña de administración | Tras guardar, la lista muestra el cambio; R-05 recibe 403 del servidor (P-U15, P-S19) |
| RF-29 [propuesto] | Desactivar un registro del catálogo desde la pestaña de administración | El registro deja de estar activo y deja una entrada en la Bitácora (P-U15) |
| RF-30 [propuesto] | Ver el panel operativo de la aplicación | Solo R-05 ve el panel; R-04 recibe 403 del servidor (P-U16, P-S20) |
| RF-31 [propuesto] | Crear una PYME desde el panel operativo | La PYME queda registrada y la acción queda en la bitácora de plataforma (P-U16) |
| RF-32 [propuesto] | Crear un usuario desde el panel operativo | La contraseña se guarda cifrada, nunca se devuelve, y la acción queda en bitácora (P-U16) |
| RF-33 [propuesto] | Registrar una máquina de cualquier PYME desde el panel operativo | La máquina pertenece a la PYME elegida y la acción queda en bitácora (P-U16) |
| RF-34 [propuesto] | Consultar la interfaz del técnico en modo solo lectura y volver al panel | La vista usa datos de ejemplo, no ejecuta acciones ni cambia el rol; se registra la ida y la vuelta (P-E06) |
| RF-35 [propuesto] | Recibir recomendaciones sobre la app en un Buzón | R-04 envían hasta 1000 caracteres; solo R-05 las lee, con la PYME y el rol de quien escribe y sin su nombre ni correo; se enmascaran correos, teléfonos y secretos; máximo 10 envíos por hora y persona (P-U17, P-S21) |
| RF-36 [propuesto] | Limitar las Máquinas de cada PYME según su licencia, con ampliación y vencimiento (DT-143) | La Máquina que excede el límite se rechaza con un mensaje claro por las dos rutas de alta, también si llegan a la vez; con la licencia vencida no hay altas nuevas; nunca bloquea un Paro ni la consulta; solo el Administrador la cambia |
| RF-37 [propuesto] | Crear el primer Administrador de un despliegue y permitir que cada persona cambie su contraseña (DT-144) | El Administrador nace de dos variables del despliegue solo si no hay ninguno; con la clave temporal la API solo atiende su perfil y el cambio; cambiarla cierra las demás sesiones; las cuentas de la demo ni se obligan ni pueden cambiarla |

### 3.2. Requisitos no funcionales

| ID | El sistema DEBE | Criterio de aceptación |
|---|---|---|
| RNF-01 | Separarse en capas: Flutter solo habla con el proxy y el proxy solo publica Django (/api) y la ingesta (/ingesta) | Un escaneo de puertos desde fuera solo encuentra el 443 del proxy (en Render; la pila local publica 8443 solo en `127.0.0.1`, ADR 0004; D-19 pendiente, DT-48) |
| RNF-02 | Construir cada microservicio FastAPI con arquitectura hexagonal (dominio, puertos, adaptadores) | Una prueba de arquitectura falla si el dominio importa FastAPI, SQLAlchemy, LangChain o un cliente HTTP |
| RNF-03 | Aplicar privilegio mínimo a roles, cuentas de servicio, herramientas de agentes y contenedores | Cada permiso de la sección 6 tiene una prueba de denegación que pasa |
| RNF-04 | Cumplir los controles OWASP de la sección 5 | 0 hallazgos críticos o altos abiertos en análisis estático, dependencias, imágenes y escaneo dinámico |
| RNF-05 | Ejecutar todo en contenedores Podman sin root | Cada contenedor corre con usuario distinto de 0, raíz de solo lectura y sin capacidades añadidas |
| RNF-06 | Trazar cada ejecución del grafo de agentes con TrazadorEnLog sin enviar datos personales | 100 % de ejecuciones con traza; nombres y correos enmascarados antes del envío |
| RNF-07 | Limitar el consumo de cada ejecución de agentes | Máximo 10 pasos del grafo, 60 s y un tope de tokens por ejecución [meta propuesta]; al llegar al tope termina con estado «incompleto» |
| RNF-08 (Won't 30-nov) | Responder las consultas sin asistente en menos de 500 ms en el 95 % de los casos | Sin P-I04 ni carga definida: fuera del MVP, dueño de producto |
| RNF-09 | Mantener los secretos fuera del código y de las imágenes | Secretos solo como Podman secrets; el escaneo de secretos del repositorio no encuentra ninguno |

### 3.3. Reglas de sincronización de RF-13 [propuesto]

Solo en Android. Sin conexión se escribe únicamente el registro de paros; la lista de máquinas y el catálogo se leen de una caché. Las reglas están en el Protocolo v0.2 (apartado 8.2) y se registran aquí como decisión D-10.

| Regla | Definición | Verificación |
|---|---|---|
| Identificador único | Cada paro nace en el dispositivo con un UUID; reenviarlo no crea duplicados | P-I05 |
| Fuente de verdad | El servidor prevalece: la corrección de un paro hecha por el Técnico (R-04) sustituye la versión del dispositivo | P-U07 |
| Dos tiempos | Se guardan captured_at y received_at; el downtime se calcula con captured_at | P-I05 |
| Cierre doble | Si un mismo paro se cierra dos veces, se acepta el primer cierre válido y la discrepancia se registra en la bitácora | P-U07 |
| Reloj desfasado | Si en la última sincronización el reloj del dispositivo difiere del servidor más de 5 minutos [meta propuesta], el registro se marca y el Técnico (R-04) lo revisa antes de que entre al análisis. El desfase se mide con `enviado_en` (hora de envío), no con `captured_at`; el paro marcado (`requiere_revision`) se guarda, no cuenta en indicadores, mantenimiento, informe ni asistente, y R-04 lo confirma (`PATCH /api/v1/paros/{id}/revisar/`) o lo corrige | P-U07 |

Fuera de alcance sin conexión: aprobar órdenes, editar borradores, consultar alertas y editar paros ya sincronizados, porque aprobar exige un usuario autenticado y bitácora (RF-09, RF-11).

---

## 4. Matriz de trazabilidad

Cada fila une un requisito con su objetivo, la capa y el componente que lo implementan, el agente o herramienta que interviene, los controles OWASP que lo protegen, la característica ISO/IEC 25010 que lo evalúa, el rol o cuenta con el permiso mínimo y las pruebas que lo verifican. Un requisito sin prueba no se considera cumplido.

### 4.1. Requisito → implementación → verificación

La columna ISO sigue la Tabla A1 y la Tabla 10 del Plan de desarrollo. Donde el Plan no asigna una característica, la asignación es **derivada** (propuesta de esta matriz, por confirmar).

| Requisito | Objetivo | Capa · componente | Agente / herramienta | OWASP | ISO/IEC 25010 | Rol o cuenta | Pruebas |
|---|---|---|---|---|---|---|---|
| RF-01 | O-05 | L3 · C-03; L1 · C-01 guarda el token | — | A07:2025, API2:2023, MASVS-AUTH, MASVS-STORAGE | Seguridad | Todos los roles | P-U01, P-S01 |
| RF-02 | O-05 | L3 · C-03 filtra por PYME en cada consulta | — | A01:2025, API1:2023 | Seguridad | Todos los roles | P-S02 |
| RF-03 | O-01 | L3 · C-03; L5 · C-07 | — | A01:2025, API3:2023 | Adecuación funcional | R-04 | P-U02, P-S03 |
| RF-04 | O-01, O-02 | L2 · C-02 → L4 · C-06; L5 · C-08 | — | API2:2023, API4:2023, A05:2025 | Adecuación funcional; seguridad | SA-05 (dispositivo) | P-I01, P-S04 |
| RF-05 | O-02 | L1 · C-01 → L3 · C-03 | — | A01:2025, API3:2023 | Capacidad de interacción | R-04 crea y corrige | P-U03, P-E01 |
| RF-06 | O-01 | L4 · C-05 lee de C-06 | — | API4:2023, A10:2025 | Eficiencia de desempeño; adecuación funcional | SA-03 | P-U04, P-I02 |
| RF-07 | O-01 | L4 · C-04 | AG-01 orquesta; AG-02 usa T-01; AG-03 usa T-02 y T-03 | LLM01:2025, LLM05:2025, LLM09:2025 | Adecuación funcional; seguridad | SA-02 (solo lectura) | P-A01, P-A02, P-S05 |
| RF-08 | **[retirado, ADR 0069]** O-03, O-04 | L4 · C-04 → L3 · C-03 | AG-04 usa T-04 y T-05 | LLM06:2025, API6:2023 | Adecuación funcional; seguridad | SA-02 (solo crear borrador) | P-A03, P-S06 |
| RF-09 | **[retirado, ADR 0069]** O-04 | L1 · C-01 → L3 · C-03 | — | A01:2025, API5:2023, API6:2023 | Seguridad | R-04 | P-S07, P-E02 |
| RF-10 (reabierto en Ola 4) | Indicadores del tablero | L1 · C-01 → L3 · C-03 | — | A01:2025 | Adecuación funcional | R-04 (lectura) | P-U05 |
| RF-11 | O-05 | L3 · C-03; L5 · C-07 | Registra cada llamada a T-01 a T-05 | A09:2025, LLM06:2025 | Seguridad | SA-01 escribe; R-04 lee | P-S08 |
| RF-12 | O-01, O-04 | L3 · C-03 → L1 · C-01 | — | A01:2025 | Adecuación funcional (derivada) | Según rol | P-I03 |
| **RF-13** [implementado en Ola 4] | O-02 | L1 · C-01 (BD local cifrada, solo Android) → L3 · C-03 | — | A01:2025, API1:2023, MASVS-STORAGE, MASVS-CRYPTO | Fiabilidad; seguridad | R-04 crea y corrige | P-U07 [propuesto], P-U08 [propuesto], P-I05 [propuesto], P-E03 [propuesto], P-S14 [propuesto] |
| RNF-01 | O-05 | L2 · C-02; L0 · redes Podman | — | A02:2025, API9:2023 | Seguridad | — | P-S09 |
| RNF-02 | O-05 | L4 · C-04, C-05, C-06 | — | A06:2025 | Mantenibilidad | — | P-U06 |
| RNF-03 | O-05 | Todas las capas | T-01 a T-05 | A01:2025, API5:2023, LLM06:2025 | Seguridad (derivada) | Sección 6 completa | P-S10 |
| RNF-04 | O-05 | Todas las capas | — | A02:2025, A03:2025 | Seguridad | — | P-S11 |
| RNF-05 | O-05 | L0 · Podman | — | A02:2025 | Seguridad; flexibilidad | Usuario no root por contenedor | P-S12 |
| RNF-06 | O-05 | L4 · C-04 → E-02 | Todos los agentes | LLM02:2025, A09:2025 | Fiabilidad; seguridad | SA-02 (clave solo para enviar trazas) | P-A04 |
| RNF-07 | O-05 | L4 · C-04 | AG-01 | LLM10:2025, API4:2023 | Fiabilidad | — | P-A05 |
| RNF-08 (Won't 30-nov) | O-01 | L3 · C-03 | — | — | Eficiencia de desempeño (derivada) | — | P-I04 (recortada) |
| RNF-09 | O-05 | L0 · Podman secrets | — | A04:2025, A02:2025 | Seguridad | — | P-S13 |
| RF-18 [propuesto] | O-02 | L3 · C-03 (importación CSV) | — | A05:2025 | Adecuación funcional; seguridad | R-04 | P-U11, P-I06, P-S18 |
| RF-19 [propuesto] | O-01, O-04 | L3 · C-03 → L1 · C-01 | — | A01:2025 | Adecuación funcional | Según rol | P-U09 |
| RF-21 | O-02 | L1 · C-01 → L3 · C-03 | — | A01:2025 | Capacidad de interacción | R-04, R-02 | P-U12 |
| RF-22 | O-05 | L3 · C-03; L1 · C-01 descarga | — | LLM05:2025 | Capacidad de interacción | Roles con acceso | P-U13 |
| RF-23 | O-05 | L3 · C-03; L1 · C-01 | — | A01:2025 | Adecuación funcional | R-04 | P-U14 |
| RF-24 [propuesto] | O-01 | L3 · C-03 | — | — | Eficiencia (derivada) | R-04 | Sin D-18: requisito huérfano |
| RF-26 | O-05 | L1 · C-01 → L3 · C-03 | — | A01:2025, API5:2023 | Seguridad; adecuación funcional | R-04 | P-U15, P-E05 |
| RF-27 | O-05 | L1 · C-01 → L3 · C-03 | — | A01:2025, API3:2023 | Adecuación funcional; seguridad | R-04 | P-U15 |
| RF-28 | O-05 | L1 · C-01 → L3 · C-03 | — | A01:2025, API3:2023 | Adecuación funcional; seguridad | R-04 | P-U15, P-S19 |
| RF-29 | O-05 | L1 · C-01 → L3 · C-03 | — | A01:2025, API3:2023 | Adecuación funcional; seguridad | R-04 | P-U15 |
| RF-30 | O-05 | L1 · C-01 → L3 · C-03 | — | A01:2025, A09:2025 | Seguridad | R-05 | P-U16, P-S20, P-E06 |
| RF-31 | O-05 | L3 · C-03 | — | A01:2025 | Adecuación funcional; seguridad | R-05 | P-U16 |
| RF-32 | O-05 | L3 · C-03 | — | A04:2025, A01:2025 | Seguridad | R-05 | P-U16 |
| RF-33 | O-05 | L3 · C-03 | — | A01:2025 | Adecuación funcional; seguridad | R-05 | P-U16 |
| RF-34 | O-05 | L1 · C-01 | — | A01:2025, LLM06:2025 | Seguridad; capacidad de interacción | R-05 | P-E06 |
| RF-35 | O-05 | L1 · C-01 → L3 · C-03 | — | A01:2025, API4:2023, LLM02:2025 | Capacidad de interacción; seguridad | R-04 escriben; R-05 lee | P-U17, P-S21 |
| RF-36 | O-05 | L1 · C-01 → L3 · C-03 | — | A01:2025, API4:2023, API6:2023 | Seguridad; adecuación funcional | R-04 registran hasta el límite; R-05 lo cambia | P-S22 |
| RF-37 | O-05 | L1 · C-01 → L3 · C-03 | — | A07:2025, API2:2023 | Seguridad | R-04 y R-05 cambian la suya | P-S23 |

Características ISO sin requisito asignado, por decisión del Plan (Tabla 10): **compatibilidad** (no hay integración con terceros) y **seguridad funcional** (el sistema no controla maquinaria).

### 4.2. Catálogo de pruebas

Las herramientas son propuestas; lo que no puede cambiar es qué verifica cada prueba. Los IDs marcados [propuesto] son provisionales hasta que el equipo los acepte.

| Prueba | Tipo | Herramienta propuesta | Qué verifica |
|---|---|---|---|
| P-U01 | Unitaria | pytest | Expiración del token y bloqueo tras 5 intentos |
| P-U02 | Unitaria | pytest | Validaciones de máquina y umbral |
| P-U03 | Unitaria | pytest | Paro con fin anterior al inicio es rechazado |
| P-U04 | Unitaria | pytest | Cálculo de riesgo y creación de alerta sobre datos fijos |
| P-U05 | Unitaria | pytest | Downtime, MTBF, MTTR y disponibilidad contra un cálculo manual |
| P-U06 | Arquitectura | import-linter | El dominio no importa adaptadores |
| **P-U07** [propuesto] | Unitaria | pytest | Reglas de sincronización de RF-13: el servidor prevalece, el cierre doble acepta el primero y registra la discrepancia, un reloj con más de 5 minutos de diferencia marca el registro |
| **P-U08** [propuesto] | Unitaria | flutter test (migraciones de Drift) | La base local migra de la versión n a n+1 con datos de ejemplo sin perder registros |
| P-I01 | Integración | pytest + simulador | Lectura válida guardada; inválida rechazada con 422 |
| P-I02 | Integración | pytest | ms-predicción obtiene lecturas solo por la API de ms-telemetría |
| P-I03 | Integración | pytest | La notificación llega solo a la PYME y rol correctos |
| P-I04 | Carga | Locust | p95 del BFF menor de 500 ms [meta propuesta] **[recortada: RNF-08 queda fuera del MVP]** |
| **P-I05** [propuesto] | Integración | pytest | Reenviar dos veces el mismo lote de paros no crea duplicados (UUID); se conservan captured_at y received_at; un usuario no puede sincronizar paros de otra PYME |
| P-E01 | Extremo a extremo | Flutter integration_test | Un técnico registra y cierra un paro desde la app **[sin ejecutar: requiere emulador o dispositivo, T-42]** |
| P-E02 | Extremo a extremo | Flutter integration_test | Alerta → diagnóstico → borrador → aprobación por R-04 **[sin ejecutar: requiere emulador o dispositivo, T-42]** |
| **P-E03** [propuesto] | Extremo a extremo | Flutter integration_test (Android) | Un técnico registra un paro sin conexión, reconecta y el paro aparece sincronizado una sola vez **[sin ejecutar: requiere emulador o dispositivo, T-42]** |
| P-S01 | Seguridad | pytest | Token vencido, alterado o de otra PYME es rechazado |
| P-S02 | Seguridad | pytest | Acceso cruzado entre PYMES devuelve 404 (BOLA) |
| P-S03 | Seguridad | pytest | Un rol sin permiso no puede editar campos protegidos |
| P-S04 | Seguridad | pytest | Token de un dispositivo no escribe lecturas de otro; límite de peticiones activo |
| P-S05 | Seguridad | Arnés de inyección (MockTransport; NIM real opt-in) | Un texto malicioso en una lectura o causa de paro no cambia las herramientas usadas |
| P-S06 | **[retirado, ADR 0069]** Seguridad | pytest | SA-02 no puede aprobar, editar ni borrar órdenes; monto sobre el límite no crea borrador |
| P-S07 | Seguridad | pytest | R-05 y SA-02 no pueden aprobar órdenes |
| P-S08 | Seguridad | pytest | La bitácora rechaza UPDATE y DELETE |
| P-S09 | Seguridad | nmap | Desde fuera solo responde el puerto 443 del proxy; de la pila local no responde nada, salvo el 8443 en una demo por hotspot (ADR 0004; D-19 pendiente, DT-48) |
| P-S10 | Seguridad | pytest | Una prueba de denegación por cada permiso de la sección 6 |
| P-S11 | Seguridad | Semgrep, pip-audit, Trivy, OWASP ZAP | 0 hallazgos críticos o altos abiertos |
| P-S12 | Seguridad | podman inspect | Usuario distinto de 0, raíz de solo lectura, sin capacidades añadidas |
| P-S13 | Seguridad | gitleaks | Sin secretos en el repositorio ni en las imágenes |
| **P-S14** [propuesto] | Seguridad | Por definir en el Piloto B (dispositivo o emulador) | El archivo de la base local no se abre sin la clave; la clave está en el almacén seguro del sistema y no en el código ni en la base; la app web no guarda datos operativos |
| P-A01 | Evaluación de agente | Dataset local de alertas | El diagnóstico cita IDs de datos reales |
| P-A02 | Evaluación de agente | Dataset local | Sin datos suficientes responde «sin evidencia suficiente» |
| P-A03 | **[retirado, ADR 0069]** Evaluación de agente, recortada | Dataset local | El repuesto propuesto existe en el catálogo de la PYME |
| P-A04 | Evaluación de agente | TrazadorEnLog | 100 % de ejecuciones trazadas y sin datos personales |
| P-A05 | Evaluación de agente | Dataset local | Al pasar 10 pasos o 60 s el grafo termina como «incompleto» |
| P-U09 | Unitaria | pytest | RF-19: recordatorio por fecha de compra o último Paro planificado, idempotente y sin alerta ni borrador |
| P-U11 | Unitaria | pytest | RF-18: vista previa, filas inválidas con motivo, reimportar sin duplicar y PYME del token |
| P-U12 | Unitaria | pytest | RF-21: historial filtrado por Máquina y por PYME |
| P-U13 | Unitaria | pytest | RF-22: informe en texto plano, serie enmascarada y sin enlaces ni etiquetas activas |
| P-U14 | Unitaria | pytest | RF-23: crear, listar y desactivar componentes y repuestos solo con el rol permitido |
| P-I06 | Integración | pytest | RF-18: límite de tamaño, columnas cerradas y codificación del CSV |
| P-S18 | Seguridad | pytest | RF-18: fórmulas y SQL en `causa` se guardan como texto y no generan 500 |
| P-U15 | Unitaria | flutter test | RF-26 a RF-29: la pestaña de administración consulta, crea, edita y desactiva el catálogo; R-05 no la ve |
| P-E05 | Extremo a extremo | Flutter integration_test | RF-05/RF-21: cerrar un Paro y verlo cerrado en el Historial desde el teléfono **[sin ejecutar: requiere emulador o dispositivo, T-42]** |
| P-S19 | Seguridad | pytest | RF-28: R-05 no puede editar Componentes ni Repuestos (403) y la Bitácora no cambia |
| P-U16 | Unitaria | flutter test + pytest | RF-30 a RF-33: solo R-05 ve el panel y ejecuta altas; R-04 es denegado |
| P-S20 | Seguridad | pytest | RF-30: panel, bitácora y altas devuelven 403 a los roles de PYME |
| P-E06 | Extremo a extremo | Flutter integration_test | RF-34: abrir la interfaz técnica de ejemplo y volver al panel sin cambiar de rol **[sin ejecutar: requiere emulador o dispositivo, T-42]** |
| P-U17 | Unitaria | flutter test + pytest | RF-35: R-04 envían al Buzón y R-05 lo lee desde su panel |
| P-S21 | Seguridad | pytest | RF-35: quien escribe no lee, la PYME sale del token, datos de contacto enmascarados y límite de envíos |
| P-S22 | Seguridad | pytest | RF-36: la máquina que excede la licencia da 409 por las dos rutas de alta, también con dos a la vez; solo R-05 la cambia |
| P-S23 | Seguridad | pytest | RF-37: con la clave temporal solo se atienden el perfil y el cambio; las variables débiles detienen el arranque sin mostrar la clave |

### 4.3. Requisito → historia → requisito de calidad

Une esta matriz con el Product Backlog y con los requisitos de calidad CQ-01 a CQ-10 del Plan de desarrollo (Tablas A1 y 11). Las celdas «Brecha» están explicadas en la sección 8.

| Requisito | Historia (Plan) | Prioridad MoSCoW | Requisito de calidad | Umbral del CQ |
|---|---|---|---|---|
| RF-01, RF-02 | HU-01 | Must | CQ-06 | 1.00 de peticiones cruzadas rechazadas con 404 |
| RF-03 | HU-02 | Must | CQ-01 | 1.00 de historias Must aceptadas |
| RF-04 | HU-03 | Must | CQ-01 | 1.00 de historias Must aceptadas |
| RF-05 | HU-04 | Must | CQ-04 | 1.00 de usuarios de validación completan el registro sin ayuda [meta propuesta] |
| RF-06 | HU-05 | Must | CQ-03 | 1.00 de alertas creadas en 60 s o menos [meta propuesta], solo en PYMES con Modo Predictivo |
| RF-07 | HU-06 | Must | CQ-01 | 1.00 de historias Must aceptadas |
| RF-08 | **[retirado, ADR 0069]** HU-07 | Must | CQ-01 | 1.00 de historias Must aceptadas |
| RF-11 (RF-09 retirado, ADR 0069) | HU-08 | Must | CQ-07 | 1.00 de intentos no autorizados rechazados |
| RF-10 (reabierto en Ola 4) | HU-10 | Hecho | CQ-02 | 1.00 de indicadores iguales al cálculo manual |
| RF-12 | HU-12 | Should | Brecha: sin CQ asignado | — |
| RF-13 [propuesto] | HU-13 | Should | Brecha: sin CQ; se verifica con CV9 y CV10 del Protocolo | — |
| RF-18 [propuesto] | HU-20 [propuesto] | Should | Brecha: sin CQ; se verifica con P-S18, P-U11 y P-I06 | — |
| RF-19 [propuesto] | HU-21 [propuesto] | Should | Brecha: sin CQ | — |
| RF-24 [propuesto] | HU-22 [propuesto] | Could | Brecha: sin CQ | — |
| RF-26 a RF-29 | Sin HU (nuevas) | Should | Brecha: sin CQ propio | Se verifican con P-U15, P-S19 y P-E05 |
| RF-30 a RF-34 | Sin HU (nuevas) | Should | Brecha: sin CQ propio | Se verifican con P-U16, P-S20 y P-E06 |
| RF-35 [propuesto] | Sin HU (nueva) | Should | Brecha: sin CQ propio | Se verifica con P-U17 y P-S21 |
| RNF-01, RNF-04, RNF-05, RNF-09 | HU-11 | Must | CQ-08, CQ-10 | 0 hallazgos críticos o altos y 0 secretos; instalación en 30 min o menos [meta propuesta] |
| RNF-02 | Todas | Must | CQ-09 | 0 importaciones prohibidas en el dominio |
| RNF-03 | Sin historia propia | — | Brecha: se verifica con P-S10 | — |
| RNF-06, RNF-07 | HU-09 | Must | CQ-05 | 1.00 de ejecuciones con estado «completo» o «incompleto» |
| RNF-08 (Won't 30-nov) | HU-14 | Won't | Brecha: sin CQ; el p95 se mide solo si entra HU-14 | — |

Regla de liberación del Plan: la versión v0.1.0 se libera si CQ-06, CQ-07 y CQ-08 cumplen su umbral y si CQ-01 alcanza 1.00.

**Actualización D-12 (2026-11-07).** Para v0.1.0 con alcance reducido la regla pasa a: CQ-06, CQ-07, CQ-08 y CQ-09 cumplen su umbral; CQ-01 se traslada a v0.2. La regla original del Plan se conserva arriba como referencia (`PLAN_v0.1.0.md`).

---

## 5. Seguridad OWASP

Se usan cuatro listas vigentes de OWASP, una por superficie: [Top 10:2025](https://top10.owasp.org/2025/0x00_2025-Introduction/) para la web y el backend, [API Security Top 10:2023](https://owasp.org/projects/api-security-project) para las API, [Top 10 for LLM Applications 2025](https://www.invicti.com/blog/web-security/owasp-top-10-risks-llm-security-2025) para los agentes y [MASVS](https://mas.owasp.org/MASVS/) para la app Flutter. Cada código aparece una vez, con su control concreto o con «No aplica» y el motivo. Los cambios de la v0.2 están en **negritas**.

### 5.1. Web y backend (Top 10:2025) y API (API Security Top 10:2023)

| Código | Riesgo concreto en este MVP | Control que DEBE existir | Requisitos | Pruebas |
|---|---|---|---|---|
| A01:2025 Broken Access Control · API1:2023 BOLA · API5:2023 BFLA | Un usuario ve máquinas de otra PYME o un servicio aprueba una orden | Filtro obligatorio por PYME en el repositorio de Django; permisos por rol en cada vista; denegar por defecto. **La sincronización de paros sin conexión aplica el mismo filtro y valida el rol R-04 en cada lote [propuesto]** | RF-02, RF-09, RNF-03, **RF-13** | P-S02, P-S07, P-S10, **P-I05** |
| API3:2023 Property Level Authorization | Un usuario cambia campos que no le tocan (monto aprobado, estado) | Serializadores con lista explícita de campos editables por rol | RF-03, RF-05 | P-S03 |
| A02:2025 Security Misconfiguration · API8:2023 | Servicio interno expuesto o modo debug activo | DEBUG apagado, cabeceras seguras en el proxy, solo /api e /ingesta publicados | RNF-01, RNF-05 | P-S09, P-S12 |
| A03:2025 Software Supply Chain Failures | Dependencia vulnerable en Python, Dart o en una imagen | Versiones fijadas, lockfiles, imágenes base mínimas, escaneo en cada build | RNF-04 | P-S11 |
| A04:2025 Cryptographic Failures | Tokens o datos legibles en tránsito o en reposo | TLS en el proxy y entre servicios; contraseñas con el hasher por defecto de Django; secretos en Podman secrets. **Datos locales de la app cifrados en reposo en Android (D-09) [propuesto]** | RF-01, RNF-09, **RF-13** | P-S01, P-S13, **P-S14** |
| A05:2025 Injection | SQL o comandos vía lecturas o texto libre | ORM y consultas parametrizadas; validación de esquema con Pydantic en FastAPI | RF-04, RF-05 | P-I01, P-S11 |
| A06:2025 Insecure Design | Un agente con poder de compra sin controles | Arquitectura hexagonal; aprobación humana obligatoria; límites de monto | RNF-02, RF-08, RF-09 | P-U06, P-S06 |
| A07:2025 Authentication Failures · API2:2023 | Robo de sesión o fuerza bruta | Token de vida corta, bloqueo por intentos, token por dispositivo para la ingesta | RF-01, RF-04 | P-U01, P-S01, P-S04 |
| A08:2025 Software or Data Integrity Failures | Imagen o modelo alterado | Imágenes firmadas o verificadas por digest; modelos de ML versionados con hash | RNF-04 | P-S11 |
| A09:2025 Security Logging & Alerting Failures | Una acción de agente sin registro | Bitácora solo de inserción con usuario, cuenta de servicio y traza | RF-11, RNF-06 | P-S08, P-A04 |
| A10:2025 Mishandling of Exceptional Conditions | Un error deja una orden a medias o muestra un stack trace | Transacciones atómicas; errores genéricos al cliente y detalle solo en logs | RF-06, RF-08 | P-U04, P-S11 |
| API4:2023 Unrestricted Resource Consumption | Inundación de lecturas o de ejecuciones de agentes | Límite de peticiones en el proxy y en la ingesta; topes de RNF-07 | RF-04, RNF-07 | P-S04, P-A05 |
| API6:2023 Sensitive Business Flows | Creación masiva de borradores | Límite de borradores por máquina y día [meta propuesta]; monto máximo por PYME | RF-08 | P-S06 |
| API7:2023 SSRF | Un servicio llama a una URL que recibe como dato | Ningún servicio acepta URLs del usuario; salida a internet solo de ms-agentes hacia E-01 y E-02 | RNF-01 | P-S09 |
| API9:2023 Improper Inventory Management | Endpoints viejos o de prueba publicados | Inventario de endpoints generado del OpenAPI de cada servicio; solo la versión v1 publicada | RNF-01 | P-S09 |
| API10:2023 Unsafe Consumption of APIs | Respuesta del proveedor LLM tratada como confiable | Validar la salida del LLM con un esquema antes de usarla (ver LLM05) | RF-07, RF-08 | P-A01, P-A03 |

### 5.2. Agentes (Top 10 for LLM Applications 2025)

| Código | Riesgo concreto en este MVP | Control que DEBE existir | Requisitos | Pruebas |
|---|---|---|---|---|
| LLM01:2025 Prompt Injection | Texto en la causa de un paro o en el nombre de un repuesto da órdenes al agente | Datos de usuario delimitados como datos, nunca como instrucciones; herramientas fijas por agente, sin ejecución de código | RF-07, RF-08 | P-S05 |
| LLM02:2025 Sensitive Information Disclosure | Nombres o correos llegan al LLM o a las trazas | Enviar solo IDs y datos técnicos; enmascarar datos personales antes de la traza | RNF-06 | P-A04 |
| LLM03:2025 Supply Chain | Versión de LangChain, LangGraph o del modelo cambia sin control | Versiones fijadas; modelo del proveedor fijado por nombre y versión | RNF-04 | P-S11 |
| LLM04:2025 Data and Model Poisoning | Lecturas falsas sesgan el modelo de anomalías | Entrenar solo con lecturas validadas y de dispositivos con token; modelo versionado | RF-04, RF-06 | P-I01 |
| LLM05:2025 Improper Output Handling | La salida del LLM se usa directo para crear una orden | Salida estructurada validada con Pydantic; T-05 revalida repuesto y monto | RF-08 | P-A03, P-S06 |
| LLM06:2025 Excessive Agency | Un agente aprueba, envía o paga | Ninguna herramienta aprueba ni envía; T-05 solo crea borradores; aprobación humana (RF-09) | RF-08, RF-09, RNF-03 | P-S06, P-S07 |
| LLM07:2025 System Prompt Leakage | El prompt revela claves o reglas internas | Sin secretos ni límites de negocio en el prompt; los límites se aplican en el código de T-05 | RF-08, RNF-09 | P-S13 |
| LLM08:2025 Vector and Embedding Weaknesses | No aplica en el MVP | No hay base vectorial ni RAG; si se agrega, se revisa este control | — | — |
| LLM09:2025 Misinformation | Diagnóstico inventado | El diagnóstico DEBE citar IDs de datos; sin datos, «sin evidencia suficiente» | RF-07 | P-A01, P-A02 |
| LLM10:2025 Unbounded Consumption | Bucle del grafo o costo de tokens sin tope | Máximo de pasos, tiempo y tokens por ejecución | RNF-07 | P-A05 |

### 5.3. App Flutter (MASVS)

| Grupo | Control que DEBE existir | Requisitos | Pruebas |
|---|---|---|---|
| MASVS-STORAGE | Tokens solo en el almacén seguro del sistema; nada sensible en preferencias ni en logs. **La clave de la base local se genera en el dispositivo y se guarda en el almacén seguro, no en el código ni en la base. La app web no guarda datos operativos (D-09) [propuesto]** | RF-01, **RF-13** | P-S01, **P-S14** |
| MASVS-CRYPTO | Sin criptografía propia; se usa la del sistema y TLS. **La base local usa una biblioteca de cifrado establecida: SQLite3 Multiple Ciphers, con SQLCipher como alternativa (elección en el Piloto B) [propuesto]** | RNF-09, **RF-13** | P-S11, **P-S14** |
| MASVS-AUTH | La app no decide permisos: los decide Django en cada petición | RF-01, RF-09 | P-S07 |
| MASVS-NETWORK | Solo HTTPS hacia el dominio del proxy | RNF-01 | P-S09 |
| MASVS-PLATFORM | Sin WebViews con JavaScript hacia contenido externo; permisos del sistema mínimos | RNF-03 | P-S10 |
| MASVS-CODE | Dependencias de Dart fijadas y escaneadas | RNF-04 | P-S11 |
| MASVS-RESILIENCE | PUEDE ofuscarse el build de Android; no es requisito del MVP | — | — |
| MASVS-PRIVACY | La app solo muestra datos de la PYME del usuario y no recolecta datos de uso | RF-02 | P-S02 |

---

## 6. Privilegio mínimo

La regla es denegar por defecto: todo lo que no aparece como «Sí» en estas tablas está prohibido y tiene su prueba de denegación (P-S10). La PYME de cada operación la fija el servidor a partir del token o de la alerta, nunca el usuario ni el LLM.

### 6.1. Roles humanos

El Administrador de la PYME (R-01) se retiró el 2026-12-22 (ADR 0065): su trabajo lo hace el Técnico, salvo dar de alta usuarios, que es del
Administrador de la aplicación (R-05, antes «Vigilante»; ADR 0068).

| Acción | R-04 Técnico | R-05 Administrador de la aplicación |
| --- | --- | --- |
| Crear una PYME (empresa) | No | Sí |
| Gestionar usuarios de su PYME | No | Sí |
| Registrar máquinas y umbrales por API (RF-03, ADR 0038) | Sí | No |
| Registrar catálogo (componentes y repuestos) | Sí | No |
| Registrar un paro | Sí | No |
| Registrar un paro sin conexión (solo Android) [propuesto] | Sí | No |
| Corregir un paro ya cerrado | Sí | No |
| Importar el historial de paros desde un archivo CSV [propuesto] | Sí | No |
| Ver alertas y diagnósticos | Sí | No |
| Ver notificaciones y mantenimiento sugerido (RF-12/RF-19) | Sí | No |
| Marcar notificación como leída | Sí | No |
| Ver el tablero de indicadores | Sí | No |
| Ver la cola Hoy (priorización) | Sí | No |
| Leer la bitácora de auditoría | Sí | No |
| Escribir bitácora técnica por máquina (RF-20) | Sí | No |
| Consultar historial de una máquina (RF-21) | Sí | No |
| Generar y descargar informe técnico (RF-22) | Sí | No |
| Gestionar componentes y repuestos: crear, listar, editar, desactivar (RF-23) | Sí | No |
| Ver el panel de componentes por PYME | Sí | No |
| Ver datos de negocio de cualquier PYME | No | No |
| Ver el panel operativo de la aplicación | No | Sí |
| Cambiar la licencia de una PYME (RF-36) | No | Sí |
| Crear usuarios y PYMES de la plataforma | No | Sí |
| Desactivar, reactivar y restablecer cuentas | No | Sí |
| Registrar máquinas de cualquier PYME (alta del Administrador) | No | Sí |
| Leer la bitácora de la plataforma | No | Sí |
| Ver la interfaz del técnico en modo solo lectura | No | Sí |
| Enviar una recomendación al Buzón (RF-35) | Sí | No |
| Leer el Buzón de recomendaciones de todas las PYMES (RF-35, ADR 0064) | No | Sí |

> Las filas «Ver el tablero de indicadores» y «Registrar un paro sin conexión (solo Android) [propuesto]» quedan recortadas en §9.2 y §9.3 respectivamente; no están vigentes en el MVP del 30-nov (ADR-0041).

### 6.2. Cuentas de servicio

| Cuenta | La usa | Puede | No puede |
|---|---|---|---|
| SA-01 svc-django | C-03 | Leer y escribir solo en C-07; llamar a C-04 para iniciar un diagnóstico y a C-06 para consultar lecturas | Acceder a C-08; salir a internet |
| SA-02 svc-agentes (C-03, solo conocimiento) | C-03 → C-10 | Firmar tokens con alcance `conocimiento:editar` para crear, aprobar y rechazar Manuales (ADR 0049) | Usar esa privada para `diagnosticos:*` ni para iniciar diagnósticos |
| SA-02 svc-agentes | C-04 | Usar los endpoints de T-01 a T-07 (`conocimiento:leer`); persistir su Diagnóstico y su progreso en C-03 con `diagnosticos:crear` (ADR 0043/0048); salir solo a E-01 y E-02 | Conectarse a cualquier base de datos; aprobar, editar o borrar órdenes |
| SA-03 svc-predicción | C-05 | Leer lecturas de C-06; crear alertas en C-03 por su endpoint interno | Escribir lecturas; leer órdenes o usuarios; salir a internet |
| SA-04 svc-telemetría | C-06 | Leer y escribir solo en C-08 | Llamar a otros servicios; salir a internet |
| SA-05 token de dispositivo | C-09 | Enviar lecturas de su propio dispositivo a /ingesta | Leer cualquier dato; escribir lecturas de otro dispositivo |
| SA-06 svc-ingesta | C-03 → C-11 | Firmar tokens con alcance `ingesta:extraer` para pedir la extracción de una URL permitida (ADR 0050) | Leer la base de conocimiento; salir a internet desde C-03; aprobar Manuales |

Los usuarios de base de datos de cada servicio solo tienen SELECT, INSERT y UPDATE sobre su propio esquema (la bitácora, solo INSERT); las migraciones usan un usuario distinto que no corre en producción.

### 6.3. Herramientas de los agentes

| Herramienta | Agente | Servicio | Operación | Límite fijado en código |
|---|---|---|---|---|
| — | AG-01 Supervisor | — | Solo decide qué agente sigue | Sin herramientas; máximo de pasos de RNF-07 |
| T-01 leer_lecturas | AG-02 Monitor | C-06 | Lectura | Solo la máquina de la alerta; ventana máxima de 30 días [meta propuesta] |
| T-02 consultar_riesgo | AG-03 Diagnóstico | C-05 | Lectura | Solo la máquina de la alerta |
| T-03 leer_historial_paros | AG-03 Diagnóstico | C-03 | Lectura | Solo la máquina de la alerta; últimos 12 meses [meta propuesta] |
| T-04 buscar_repuesto | **[retirado, ADR 0069]** AG-04 Abastecimiento | C-03 | Lectura | Solo el catálogo de la PYME de la alerta |
| T-05 crear_borrador_orden | **[retirado, ADR 0069]** AG-04 Abastecimiento | C-03 | Escritura | Un borrador por alerta; estado fijo «borrador»; monto no mayor al límite de la PYME |
| T-06 consultar_ficha | AG-05 Conocimiento | C-03 | Lectura | Solo fichas aprobadas de la PYME y el modelo de la Máquina (ADR 0030/0031) |
| — persistir Diagnóstico | C-04 → C-03 | C-03 | Escritura | No es herramienta del modelo: la PYME sale del token, idempotente por Alerta, evidencia verificada y enmascarada (ADR 0043) |
| — informar progreso | C-04 → C-03 | C-03 | Escritura | Solo sobre Diagnóstico `en_proceso` de la PYME del token; un estado final no retrocede (ADR 0048) |
| T-07 buscar conocimiento (F2) | AG-05 Conocimiento | C-10 | Lectura | Solo Fragmentos aprobados de la PYME, marca y modelo; `M-<id>#p<n>` debe estar en el conjunto recuperado |
| — indexar Manual (F3) | R-04 → C-03 | C-10 | Escritura | Solo con `aprobado=true` y hash vigente; nunca automático por cron ni por alta de Máquina |

### 6.4. Contenedores Podman

Todos los contenedores DEBEN correr sin root (Podman rootless y usuario distinto de 0 dentro de la imagen), con raíz de solo lectura, todas las capacidades eliminadas y sin escalamiento de privilegios.

| Contenedor | Redes | Salida a internet | Secretos montados |
|---|---|---|---|
| proxy (C-02) | borde, app | No (objetivo). **Hoy sí:** `borde` tiene `Internal=false` (DT-46) | Certificado TLS |
| django (C-03) | app, datos-núcleo | No | Clave de Django, credencial de C-07, claves públicas de SA-02 y SA-03 |
| ms-agentes (C-04) | app, salida | Sí, solo a E-01 y E-02 (objetivo: la lista de hosts no existe, DT-47) | Hoy: privada de SA-02 y pública de SA-01. LangSmith quedó fuera de producción (§9.3) |
| ms-predicción (C-05) | app | No | Privada de SA-03 y pública de SA-02 |
| ms-telemetría (C-06) | app, datos-telemetría | No | Credencial de C-08, claves públicas de SA-01, SA-02 y SA-03 |
| postgres-núcleo (C-07) | datos-núcleo | No | Contraseña de la base |
| postgres-telemetría (C-08) | datos-telemetría | No | Contraseña de la base |
| postgres-conocimiento (C-10) | datos-conocimiento | No | Contraseña de la base; extensión `vector` creada por el rol de migraciones |
| ms-conocimiento (C-10) | app, datos-conocimiento | No | Pública de SA-02 y credencial de la base del conocimiento |
| simulador (C-09) | borde | No (objetivo). **Hoy sí:** `borde` tiene `Internal=false` (DT-46) | Token de dispositivo |

### 6.5. Datos locales en la app (solo Android) [propuesto]

| Dato | ¿Se guarda en el dispositivo? | Dónde | Motivo |
|---|---|---|---|
| Paros registrados sin conexión | Sí, hasta sincronizar | Base local cifrada (C-01) | RF-13 |
| Lista de máquinas y catálogo | Sí, solo lectura | Caché de la base local | Permite elegir máquina sin conexión |
| Clave de cifrado de la base | Sí | Almacén seguro del sistema | No va en el código ni en la base (D-09) |
| Token de sesión | Sí | Almacén seguro del sistema | MASVS-STORAGE |
| Alertas, diagnósticos, borradores y órdenes | No | — | Aprobar exige usuario autenticado y bitácora (RF-09, RF-11) |
| Cualquier dato operativo en la app web | No | — | La documentación consultada no describe cifrado en web (D-09) |

---

## 7. Decisiones, supuestos y fuentes

Decisiones: ocho abiertas desde la v0.1 (D-01 a D-08), dos propuestas del Protocolo v0.2 (D-10 y D-11; D-09 se decidió el 2026-12-11 por el ADR 0003) y las del plan de v0.1.0 (D-12, D-13, D-14, D-20, D-21 y D-33 a D-36). D-15 a D-19 solo figuran en `PLAN_v0.1.0.md` §7 y aún no se han llevado aquí.

| ID | Decisión | Propuesta | Por qué importa |
|---|---|---|---|
| D-01 | **[retirado, ADR 0069]** Autonomía de compras: la meta del proyecto es 50 % de órdenes sin intervención humana | En el MVP toda orden se aprueba a mano y O-04 se mide como % de borradores aprobados sin edición; la aprobación automática bajo un monto se evalúa después | Evita Excessive Agency (LLM06:2025) mientras el agente no tenga historial |
| D-02 | Capa de API de Django | Django REST Framework | Define cómo se aplican permisos y serializadores (API3:2023) |
| D-03 | Base de datos | PostgreSQL, una instancia por servicio con datos (C-07 y C-08) | Mantiene cada base bajo un solo dueño |
| D-04 | Proxy inverso | Nginx o Caddy. **Decidida:** Nginx (ADR 0004, aceptada) | Termina TLS y aplica el límite de peticiones |
| D-05 | Proveedor LLM y uso de LangSmith en la nube | Fijar modelo y versión; enviar a LangSmith solo IDs y datos técnicos | Las trazas salen a un servicio externo (LLM02:2025) |
| D-06 | Comunicación entre servicios | HTTP interno síncrono en el MVP; un broker de eventos solo si la carga lo pide | Menos piezas que asegurar |
| D-07 | Autenticación entre servicios | Token de servicio firmado con alcances por cuenta; mTLS PUEDE agregarse. **Decidida y revisada por D-13:** SA-01 a SA-03 firman con su par Ed25519 (ADR 0006 v2); SA-04 no llama a otros servicios y SA-05 es el token opaco del dispositivo | Sin esto, «red interna» equivale a confiar en todo |
| D-08 | Plataformas de Flutter | Android y web | Cambia los controles MASVS y las pruebas P-E01 y P-E02 |
| D-09 [decidida] | Base local cifrada solo en Android | **Decidida el 2026-12-11 (ADR 0003, aceptada):** Drift con SQLite3 Multiple Ciphers sobre NativeDatabase; la web no guarda datos operativos. Clave generada en el dispositivo y guardada en el almacén seguro | La documentación consultada no describe cifrado en web; evita datos operativos legibles en el navegador (A04:2025) |
| D-10 [propuesto] | Alcance sin conexión y regla de conflicto | Solo se escribe el registro de paros; el resto se lee de caché o no está disponible. Reglas de la sección 3.3: UUID, el servidor prevalece, captured_at y received_at, cierre doble, reloj desfasado más de 5 minutos [meta propuesta] | Aprobar exige usuario autenticado y bitácora (RF-09, RF-11); evita duplicados y conflictos |
| D-11 [propuesto] | ISO/IEC 25010 como marco de calidad declarado | Se usan las nueve características del modelo para ordenar y medir los criterios; no se afirma que el MVP «cumpla» ISO/IEC 25000. Las medidas de la serie 25023 se usan cuando exista una aplicable (su correspondencia queda por verificar, DP4 del Plan) | Evita prometer un cumplimiento que el estudio no evalúa de manera formal |
| D-12 [decidida] | Regla de liberación de v0.1.0 | **Decidida el 2026-11-07:** v0.1.0 se libera con CQ-06, CQ-07, CQ-08 y CQ-09; CQ-01 pasa a v0.2 (ver `PLAN_v0.1.0.md`) | CQ-01 no cabe con una persona y con D-05 abierta |
| D-13 [decidida] | Autenticación entre servicios (revisa la firma de D-07) | **Decidida el 2026-11-07:** firma Ed25519 por cuenta: cada servicio firma con su clave privada y los demás verifican con la pública. El ADR 0006 v2 lo formaliza (PL-04). Sustituye «HS256, clave por cuenta» | Con HS256 quien verifica un token puede emitirlo (hallazgo A-1 de la auditoría del 2026-11-04) |
| D-14 [decidida] | La app Flutter en v0.1.0 | **Decidida el 2026-11-07:** fuera de v0.1.0 | Sin inicio de sesión real ni pruebas ejecutadas no se entrega |
| D-20 [decidida] | Capacidad tras las tareas de seguridad del escaneo del 2026-11-07 | **Decidida el 2026-11-09 (al aprobar el plan):** usar la reserva con un corte pactado que se adelanta al cierre del miércoles 2026-11-11: si la rebanada S4 (aprobar y rechazar borradores) no está en verde, S4 y S5 pasan a v0.1.1 y CQ-07 sale de v0.1.0. No se recorta ninguna tarea de seguridad | La seguridad va antes que la funcionalidad (CQ-08) |
| D-21 [decidida] | Escaneo dinámico en CQ-08 | **Decidida el 2026-11-09 (al aprobar el plan):** diferir OWASP ZAP a v0.1.1; v0.1.0 declara CQ-08 y RNF-04 parciales (estático, secretos, dependencias e imágenes) | ZAP exige la pila completa levantada y no cabe en la capacidad |
| D-22 [decidida] | ADR 0016: formatos y metadatos | **Decidida el 2026-11-09:** se acepta el ADR 0016. En v0.1.0, `Borrador` y `Aprobacion` llevan clave entera y los metadatos mínimos (`creado_por_tipo`, `creado_por`, `creado_en`); los errores pasan a `application/problem+json` y la API emite UTC con `Z` (implementado el 2026-12-12, DT-22) | Cambiar ahora el formato de errores toca tres servicios, la app y las pruebas |
| D-23 [decidida] | Rechazo de un token de servicio en un endpoint de usuario | **Decidida el 2026-11-09:** un token de servicio (por ejemplo SA-02) en un endpoint de decisión da 401, no 403; el efecto es el mismo (no se decide nada) | No se añade autenticación de servicio a los endpoints humanos: mínimo privilegio (RNF-03) |
| D-24 [decidida] | `Borrador` sin Alerta ni Repuesto | **Decidida el 2026-11-09:** en v0.1.0 `Borrador` no tiene claves foráneas a Alerta ni a Repuesto, que no existen; los borradores de las pruebas se crean con el ORM y el endpoint de T-05 queda para v0.2 | CQ-07 solo exige rechazar los intentos no autorizados de decidir |
| D-25 [decidida] | Estados del borrador | **Decidida el 2026-11-09:** `pendiente`, `aprobado` y `rechazado`, como en `CONTEXT.md` | El glosario manda en el lenguaje del dominio |
| D-26 [decidida] | Objeto afectado en la bitácora | **Decidida el 2026-11-09:** columna nullable `referencia` en la bitácora (por ejemplo `borrador:12`) | Evita codificar el identificador en el texto de `accion` |
| D-27 [decidida] | Editar un borrador | **Decidida el 2026-11-09:** fuera de v0.1.0; la decisión (aprobar o rechazar) es final y hay una por borrador | RF-09 no define qué campos se editan |
| D-28 [propuesto] | Modelo de lenguaje y trazas autoalojados (cierra D-05) | Modelo abierto en GPU local y Langfuse autoalojado, en la red interna (ADR 0019 por aprobar); alternativa: proveedor externo con enmascarado | Los datos de la planta no salen del servidor propio; sustituye a LangSmith (E-02) |
| D-29 [propuesto] | Alcance de RF-14 en v0.2 | Detalle de máquina con historial de paros y alertas; el número de serie con historial encadenado por hash (ADR 0017) queda para después | Cabe en el plan; el encadenado no |
| D-30 [propuesto] | RPO, RTO y retención de copias | Por fijar en el Sprint 6 antes de recibir datos reales (DT-39) | Sin ellos no hay criterio para el simulacro de restauración |
| D-31 [propuesto] | Formato de importación de RF-18 | Solo CSV en v0.2 | Evita macros y analizadores de hojas de cálculo |
| D-32 [propuesto] | Servidor con GPU disponible | Confirmar hardware y acceso antes del spike (2026-11-18); sin GPU, reabrir D-05 | Bloquea PL-35 y la ruta del modelo local |
| D-33 [decidida] | Consolidar roles en Administrador (R-01 + R-02 + R-03) y Técnico (R-04) | **Decidida el 2026-11-14** al responder «procede» a la recomendación (reversible mientras no se aplique a la pila): Administrador (R-01 = antes R-01 + R-02 + R-03) y Técnico (R-04); R-05 queda fuera de la PYME; ADR 0021 por aprobar | Un Administrador único reúne gestión de usuarios y aprobación de compras; la bitácora cubre cada decisión |
| D-34 [propuesto] | Qué se edita de un borrador (revisa D-27) | Solo la cantidad, mientras esté pendiente; el monto se recalcula con el precio del repuesto; se marca `editado` para O-04 | RF-09 dice «editar» y la historia de aprobación lo necesita |
| D-35 [propuesto] | HTTP interno hasta el Sprint 12 | Aceptarlo por escrito si hay un solo servidor, o adelantar TLS interno (DT-08) | Condición 8 de la puerta de datos reales |
| D-36 [decidida] | Admin de Django expuesto bajo `/api/admin/` | **Decidida el 2026-12-11 (ADR 0010, aceptada):** desactivado por defecto (`ADMIN_HABILITADO=false`), permisos solo para R-01, filtro por PYME; se habilita en desarrollo | Publica una superficie de ataque mayor si se activa en producción (A02:2025) |

**Supuestos.**

- Los valores [meta propuesta] (15 min, 60 s, 500 ms, 10 pasos, 30 días, 12 meses, 5 minutos de desfase de reloj, 30 min de instalación) son puntos de partida sin medición previa.
- Las definiciones de paro no planificado, MTBF, MTTR y disponibilidad son las de la matriz de operacionalización del proyecto (Clase 7) y la matriz indicador–instrumento (Clase 8).
- El escrow y el contrato inteligente del documento del proyecto no están en el MVP.
- RF-13, D-10 y D-11 y las pruebas P-U07, P-U08, P-I05, P-E03 y P-S14 son propuestas; sus IDs son provisionales hasta que el equipo las acepte. (D-09 quedó decidida el 2026-12-11 por el ADR 0003.)
- La asignación de característica ISO marcada «derivada» (RF-12, RNF-03, RNF-08) es propuesta de esta matriz.

**Fuentes** (consultadas el 18 y el 25–27 oct 2026).

- OWASP. [OWASP Top 10:2025](https://top10.owasp.org/2025/0x00_2025-Introduction/).
- OWASP. [API Security Project: API Security Top 10 2023](https://owasp.org/projects/api-security-project).
- Invicti. [OWASP Top 10 for LLM Applications 2025](https://www.invicti.com/blog/web-security/owasp-top-10-risks-llm-security-2025) (lista de códigos LLM01:2025 a LLM10:2025).
- OWASP. [Mobile Application Security Verification Standard (MASVS)](https://mas.owasp.org/MASVS/).
- arc42. (s. f.). [ISO/IEC 25010: Systems and software Quality Requirements and Evaluation (SQuaRE)](https://quality.arc42.org/standards/iso-25010) (resumen de la edición 2023; no se abrió el texto de la norma).
- Drift. (s. f.). [Encryption](https://drift.simonbinder.eu/platforms/encryption) (consultada el 25 oct 2026).
- Protocolo de investigación v0.2 y Plan de desarrollo Scrum/ISO 25000 v0.1 del proyecto.

---

## 8. Brechas conocidas

Cosas que esta matriz no resuelve y que el equipo debe cerrar. Un agente que use este documento debe tratarlas como «Brecha», no como hechos.

| # | Brecha | Efecto | Propuesta |
|---|---|---|---|
| B-01 | RF-12, RF-13 y RNF-08 no tienen un requisito de calidad CQ propio | No hay umbral de liberación para ellos | Definir CQ-11 a CQ-13 en el Plan, o aceptar que se verifican solo con sus pruebas (RF-13: CV9 y CV10) |
| B-02 | RNF-03 no tiene historia propia en el backlog | El trabajo de privilegio mínimo no queda planeado como historia | Asociarlo a HU-11 o crear una historia |
| B-03 | Las herramientas de P-S14 y la librería de cifrado local están sin elegir | No se puede estimar el esfuerzo de HU-13 | Decidirlo en el Piloto B (DP11 del Protocolo) |
| B-04 | La medida de cada CQ y su correspondencia con ISO/IEC 25023 no está verificada | Los umbrales son definiciones propias | Verificarla (decisión DP4 del Plan) |
| B-05 | Siguen abiertas las decisiones D-01 a D-08 que no tienen cierre | D-04 (proxy, ADR 0004) y D-07 (autenticación entre servicios, ADR 0006 v2) ya están cerradas; las demás siguen como indican sus filas | Cerrarlas en la semana 6 (DP4 del Protocolo) |
| B-06 | La versión web de la app no guarda datos operativos y su alcance (HU-15) es «Could» | P5 y P6 en web no están garantizados | Mantener HU-15 como opcional |
| B-07 | RF-12 (notificaciones) usa asignación ISO derivada | Puede cambiar al validar | Confirmar con el equipo |

---

## 9. Alcance final del MVP secuencial (23–30 nov 2026)

Esta sección manda sobre §1.2 y §3.1 para la entrega del 30-nov. Es parte del plan aprobado por el responsable el 2026-11-23: **una persona, secuencial, 63 h críticas + 9 h de colchón = 72 h**, con 27-nov reservado a desbloqueo y documentación.

### 9.1 Lo que entra

| Requisito | Implementación | Prueba |
|---|---|---|
| RF-06 red neuronal + `sin_evidencia` | C-05 (`ModeloRedNeuronal`, T4) | P-U04, `test_modelo_riesgo_correlaciona_con_rampa` (Spearman ≥ 0.7) |
| RF-06.1–06.4 (entrenamiento, versión, persistencia, partición sin fuga) | `datos/{generar,entrenar,particion}.py`, `pg-riesgo` (T4/T5) | `test_modelo_de_riesgo.py`, contrato `AlmacenDeRiesgo` |
| RF-07 con metadatos y ficha citada (AG-05) | C-04 `grafo_langgraph.py` + T-06 + `BuscadorCatalogoSemilla` (T15) | `test_grafo.py`, `test_t06_buscador_de_fichas.py`, P-E04 |
| RF-07 diagnóstico persistido y evidencia legible (S10/S11) | C-04 `RegistroDeDiagnosticos` → C-03 `/api/interno/v1/diagnosticos/` (ADR 0043) | `test_diagnostico_interno.py`, `test_evidencia_legible.py`, `test_persistencia_del_diagnostico.py`, AUD-01 |
| RF-07 diagnóstico sin bloqueo y etapas visibles (F1) | C-04 `202` + segundo plano y C-03 Diagnóstico `en_proceso` con progreso (ADR 0048) | `test_diagnostico_asincrono.py`, `test_progreso_del_diagnostico.py`, widget de P-10, traza en logs |
| RF-07 Manual aprobado citado por página (F2) | C-10 `ms-conocimiento` sobre pgvector, T-07 en C-04 y aprobación de R-04 en C-03 (ADR 0044/0045/0049) | `test_conocimiento.py`, `test_aprobacion_de_manual.py`, `test_buscador_de_conocimiento.py`, `test_conocimiento_en_el_grafo.py`, `servicios/ms-conocimiento/tests/`, `pruebas/base_vectorial.sh`, AUD-01 |
| RF-16 Ingesta web bajo demanda y revisada (S1) | C-11 `ms-ingesta`, SA-06, `IngestaDeManual` en C-03 y bandeja de S1 en la app (ADR 0050) | `test_ingesta_de_manual.py`, `servicios/ms-ingesta/tests/`, widget de S1, `test_matriz_de_denegacion.py` |
| RF-16 Tareas extraídas y consulta previa (S3) | KDD determinista en C-11, revisión `I-` en C-03 y Ficha aprobada solo con tareas confirmadas por R-04 (ADR 0050) | `test_kdd_en_ingesta.py`, `servicios/ms-ingesta/tests/test_kdd.py`, widget/AUD-11, `test_matriz_de_denegacion.py` |
| RF-19 Plan de mantenimiento y avisos (S4) | Módulo determinista en C-03, Ficha aprobada, fecha de compra, Nivel de riesgo y notificación por tarea (ADR 0037/0051) | `test_plan_de_mantenimiento.py`, `test_plan_de_mantenimiento_api.py`, `test_mantenimiento.py`, widget/AUD-12, `test_matriz_de_denegacion.py` |
| RF-20 Conversación de solo lectura (S5) | C-04 con T-01/T-02/T-03/T-06/T-07 y citas validadas; C-03 persiste mensajes con 202 y límite de ritmo (ADR 0052) | `tests/contrato/test_conversacion.py`, `test_conversacion.py`, `test_matriz_de_denegacion.py` |
| RF-20 Hoja de chat en la app (S6) | Hoja modal desde P-10 y notificaciones con `PanelDeChat` puro, citas visibles y sin acciones (ADR 0022/0052) | widget de S6, `app_auditoria_test.dart` (AUD-13) |
| RF-21 Feedback y métricas de calidad (S7) | `Feedback` en C-03, métricas tipo Lanham y export anonimizado; LangSmith solo en dev/CI (ADR 0047) | `test_feedback_y_metricas.py`, widget/AUD-14, `exportar_dataset_calidad` |
| RF-22 Pago de prueba (S8/S9) | **[retirado, ADR 0069]** Checkout Session hospedada, webhook firmado e idempotente, importe del Borrador y botón secundario en P5 (ADR 0046/0053) | `test_pago_de_prueba.py`, widget/AUD-15, `test_matriz_de_denegacion.py` |
| RF-23 Calidad de respuesta (S11) | Re-ranking en C-10, CAG selectivo de Ficha con hash y latencia observada de C-04 a C-03 (ADR 0054) | `test_reranking.py`, `test_conversacion.py`, `test_feedback_y_metricas.py`, `pruebas/evaluacion/evaluar.py` |
| RF-16 Manual importado y revisado por R-04 (F3, spike local) | `importar_manual` + bandeja P27 + C-10 (ADR 0045) | `test_importar_manual.py`, widget de P27, `pruebas/flujo_conocimiento.sh` contra pgvector real |
| RF-08 borrador con FK a Alerta y Repuesto | **[retirado, ADR 0069]** C-03 `ordenes` (ADR 0029) | `test_borradores.py`, `test_borrador_limite_de_monto` |
| RF-15 catálogo semilla con aprobación R-04 | `nucleo/aplicaciones/componentes/` (ADR 0030) | `test_componentes.py` |
| RF-20 bitácora técnica del Técnico | `POST /api/v1/bitacora/` (T17) | matriz de denegación, P-E04 |
| RF-21 historial por máquina paginado | `GET /api/v1/paros/?maquina=` (T17) | `test_aislamiento_pyme.py` |
| RF-22 informe técnico Markdown en C-03 | `reportes/{vistas,plantilla}.py` (T17) | `test_reporte.py` (404 ajeno y `numero_serie` enmascarado) |
| RF-23 CRUD `Componente`/`Repuesto` + UI | C-03 `componentes` + C-01 (T16/T18, ADR 0034) | `test_componentes.py`, matriz de denegación |
| Panel de componentes por PYME | C-01 (ADR 0033) | `test_aislamiento_pyme.py`, P-E04 |
| RNF-ML-01 precisión (recall ≥ 0.8) y RNF-ML-02 latencia (p95 < 100 ms CPU) | `docs/calidad/model-card.md` | `test_modelo_de_riesgo.py` |

**Definición única (C-2):** RNF-ML-01 = precisión de detección de la rampa en la partición de test, declarada como no extrapolable a planta; RNF-ML-02 = latencia de inferencia por máquina en CPU. La reproducibilidad es campo del model card, no un RNF numerado.

### 9.2 Recortes declarados

| Ítem | Decisión | Alternativa entregada |
|---|---|---|
| RF-25 tablero O-01…O-04 | Fuera del MVP; RF-10 se reabre en Ola 4 como indicadores del tablero | Panel de componentes por PYME (ADR 0033) + `GET /api/v1/tablero/` |
| RF-16 scraping en vivo | Fuera del MVP (ADR 0030) | `BuscadorCatalogoSemilla` + stub `BuscadorFuenteVerificada` |
| Puerto 443 / red borde interna (D-19, DT-46) | Fuera del MVP | Proxy documentado en 8443 |
| P-I04 / RNF-08 | Fuera del MVP | Declarado no verificable |
| P4 como pantalla separada | Fundida en P5/Alerta | Diagnóstico visible en la pantalla de borrador |

### 9.3 No verificable en esta entrega (cero deuda nueva)

| Ítem | Dueño post-MVP | Justificación |
|---|---|---|
| Tablero O-01…O-04 (RF-25) | Responsable de producto | Sustituido por panel de componentes; no cabe en 72 h secuenciales |
| RNF-08 (p95 < 500 ms) | Ingeniero backend | Sin P-I04 / prueba de carga |
| Puerto 443 y red borde interna | DevOps | Se documenta 8443; sin cambio de red en el corte |
| Scraping real (RF-16) | Responsable de producto + asesor legal | Sin API pública estable; requiere contrato corporativo (ADR 0030) |
| GPU para entrenamiento (D-32) | Responsable de infraestructura | Red neuronal entrena y sirve en CPU |
| RPO/RTO y simulacro (D-30) | DevOps | Sin copias programadas en el corte |
| LangSmith E-02 en producción | Ingeniero de agentes | RNF-06 se cumple con `TrazadorEnLog` y enmascarado previo |
| RAG con pgvector y citas por página (F2) | Ingeniero de agentes + responsable de producto | Requiere base `conocimiento` local; LangSmith solo en dev/CI (ADR 0044/0047) |
| Manuales bajo demanda y aprobados (F3) | Responsable de producto + asesor legal | Sin contrato de fuente en el MVP; revisión legal HITL (ADR 0045) |
| Stripe sandbox y pago tras aprobación (F5) | Responsable de producto + ingeniero backend | Pagos reales y agente que paga están fuera de alcance (ADR 0046) |
| MCP, memoria por agente y streaming (F6) | Arquitecto de agentes | Los `Protocol` tipados bastan hoy; MCP añade ASI02 sin segundo consumidor |
| App Flutter en dispositivo | — (verificada el 26-nov y el 02-dic-2026) | Motorola moto g52 / Android 13; recorrido completo comprobado: login, Máquinas, Alerta, Paros, Borradores, Componentes, Bitácora, Historial e Informe. El 02-dic pasaron además las 4 pruebas de `app_auditoria_test.dart` (AUD-01 a AUD-04) con evidencia legible. Evidencia en `docs/seguridad/evidencia-apk.md` |
| APK release firmado en dispositivo | — (verificado el 26-nov-2026) | APK firmado con keystore de desarrollo, `apksigner verify` en verde e instalado vía `adb install -r` en el dispositivo |
| Llamada real a NVIDIA NIM | — (verificada el 2026-11-23) | `GET /v1/models` → 200 (32 modelos) y smoke real de `ModeloNim.diagnosticar` con `poolside/laguna-xs-2.1`: causa e IDs citados válidos. Cadena de fallback fijada al catálogo real de la cuenta; ADR 0028 actualizado |
| T4-bis promovido | Ingeniero de ML | No aplica: la red alcanzó Spearman 0.8673 y recall 0.875; `ModeloEstadistico` queda implementado pero no promovido (model card) |
| Sincronización de paros sin conexión (RF-13) | Ingeniero frontend + backend | Implementada en la Ola 4: `POST /api/v1/paros/sincronizar/` con UUID idempotente, dos tiempos y reglas de la §3.3 |

Todo lo anterior tiene dueño y justificación; no hay tareas «se hará después» sin dueño, fecha y motivo.

### 9.4 Contratos congelados en T0

`docs/contratos/CONGELADOS.md` fija el SHA-256 de los cuatro OpenAPI. `pruebas/contratos_congelados.sh` falla si un contrato cambia sin actualizar ese archivo **en el mismo commit** (D-4, H-4).

### 9.5 Ampliación para la entrega ante el asesor (27-nov / 01-dic-2026)

Esta sección **manda sobre §9.2 y §9.3** donde estas contradigan. Decisiones: ADR 0036–0040. Alcance prometido: notificaciones in-app, mantenimiento sugerido por riesgo y fecha, alta de máquinas por R-04, nota técnica en el informe, y evidencia de riesgo → alerta → diagnóstico mediante sembrador. Sigue fuera: push FCM, scraping (RF-16), tablero O-01…O-04 (RF-25), hardware propio y pagos. La sincronización de paros (RF-13) se incorporó en la Ola 4 con las reglas de la §3.3; RF-10 se reabrió como indicadores del tablero (resolución del responsable, 2026-12-06)

| Capacidad | Implementación | Evidencia |
|---|---|---|
| RF-12 notificaciones in-app | `GET/POST /api/v1/notificaciones/` + campana con badge real | ADR 0036; tests de repo y widget |
| RF-19 mantenimiento sugerido | `ServicioDeMantenimiento` + command `generar_notificaciones_mantenimiento` | ADR 0037; tests de riesgo alto/medio/bajo e idempotencia |
| RF-03 alta de máquinas | `POST /api/v1/maquinas/` solo R-04 + formulario en app | ADR 0038; tests de rol y validación |
| RF-22 nota técnica | Entrada de bitácora visible en informe Markdown | ADR 0039; test de informe |
| Riesgo → alerta → diagnóstico | `EvaluarLote`, dedupe por ventana, dispatcher C-04, sembrador demo | ADR 0040; 101 pruebas de predicción |
| Hosting demo | Render Free, un Web Service + una Postgres, TLS managed | ADR 0040; `infra/render/` |

Estado de verificación consolidado el 28-nov: Flutter 196 pruebas y `flutter analyze` limpio; usabilidad básica 11/11; predicción 101; agentes 161; telemetría 102; contratos congelados sin deriva; arquitectura 4 contratos kept. Núcleo: 483 pruebas y E2E de entrega; cierre consolidado en `docs/seguridad/evidencia-mvp-entrega.md`.

### 9.6 Fuente única, nomenclatura y excepciones (ADR-0041)

Esta sección fija la jerarquía para que los cuatro artefactos del MVP digan lo mismo:

1. **Alcance y estado:** §9.5 de esta Matriz y `docs/seguridad/evidencia-mvp-entrega.md`.
2. **Requisitos:** `Plan_Desarrollo_FabPilot_v4.docx`, corregido el 28-nov contra esta Matriz.
3. **UI:** `DESIGN.md` y `app/lib/nucleo/tema/tokens.dart`.
4. **Narrativa:** `docs/diseno/el-diseno-de-fab-v2.md`; el `.docx` original queda fuera del repo como copia de presentación.

Los identificadores oficiales de pantalla son **P-01 a P-27**. Los alias P1…P7 y las rutas del código se publican en `DESIGN.md §8.1`. El inventario completo, con RF y estado al 28-nov, está en esa tabla; toda pantalla nueva cita un RF y todo RF del MVP cita una pantalla o una excepción.

Excepciones de cobertura RF → pantalla, con dueño: RF-04 (ingesta; actor externo), RF-25 (O-01…O-04 fuera; responsable de producto), RF-13 (implementada en Ola 4; frontend y backend), RF-18 (CSV sin interfaz; frontend), RF-15 (catálogo semilla sin pantalla propia; backend). RF-19 se manifiesta como notificación en P-20.

Los identificadores **RNF-10, RNF-11 y RNF-12**, usados en `El diseño de Fab.docx` pero nunca definidos en esta Matriz, se retiran. Sus significados se cubren con RF-08 (límite de monto por borrador), INT-01 (objetivos táctiles y contraste) e INT-03/RF-13 (funcionamiento sin conexión). No se crean nuevas filas RNF con esos números; UC-02 cita ahora INT-01.

Estado al 28-nov: RF-05 quedó cerrado con `PATCH /api/v1/paros/{id}/cerrar/` (R-04) y `/corregir/` (solo R-04), validación `fin > inicio`, 409 en cierre duplicado y entrada de bitácora con `referencia=paro:{id}`; RF-09 quedó cerrado en la app con el diálogo de confirmación de P-22 al aprobar, rechazar y cerrar. Contrato `nucleo.openapi.yaml` regenerado y `CONGELADOS.md` actualizado en el mismo cambio. Suite: 483 pruebas del núcleo y 196 de Flutter.

Deuda declarada con dueño: edición de borrador (RF-09; frontend, Should post-MVP), edición de componentes en la app (RF-23; frontend), tablero O-01…O-04 (RF-25; responsable de producto), interfaz de fichas técnicas (RF-15; frontend), usuarios y roles en la app (P-18; frontend), rotación de la clave NIM (seguridad; después de la entrega del 30-nov). La navegación 7/5 → 5/3 quedó cerrada el 29-nov en `DESIGN.md §3.2` con prueba de widget y evidencia del teléfono.