# Mantenimiento predictivo multiagente para PYMES manufactureras

MVP *software-first* que convierte lecturas de condición de máquinas en alertas, diagnósticos explicables y **borradores** de orden de refacción que una persona aprueba. No requiere hardware propio: los datos llegan de un simulador, de archivos CSV o de dispositivos con token.

> **Para el agente de terminal.** Este archivo es la fuente de contexto del proyecto. Tu primera tarea es leerlo completo y producir un **plan de slices verticales** para el MVP siguiendo la sección [Cómo planificar](#cómo-planificar-los-slices). No escribas código de producción antes de que el plan esté aprobado por la persona que te lo pidió.

---

## 1. Problema y propósito

Una PYME manufacturera (20–200 empleados, 5–50 máquinas) tiene poca redundancia: una falla no planificada detiene un proceso completo y, además, la reparación espera un repuesto. El sistema busca:

1. Detectar el riesgo de falla a tiempo (alerta).
2. Explicar la causa probable con evidencia citada (diagnóstico).
3. Preparar el pedido del repuesto antes de que la máquina falle (borrador de orden).
4. Dejar la decisión final a una persona y registrar todo (aprobación y bitácora).
5. Medir el efecto: paro no planificado, MTBF, MTTR, disponibilidad, días de procurement y % de borradores aprobados sin edición.

**Principio rector:** el agente propone, la persona decide. Ninguna herramienta de agente aprueba, envía ni paga una orden.

## 2. Alcance del MVP

| Dentro | Fuera |
|---|---|
| Ingesta de lecturas (simulador, CSV, dispositivo con token) | Sensores físicos, gateways, PLC y SCADA |
| Riesgo por máquina y alertas (ML clásico) | Aprendizaje profundo |
| Diagnóstico y borrador de orden por agentes | Aprobar, enviar o pagar órdenes desde un agente |
| Registro de paros, aprobación humana, bitácora técnica e historial por máquina (RF-20, RF-21) | iOS, escritorio, integración con ERP de terceros |
| Informe técnico Markdown (RF-22), CRUD de componentes y repuestos (RF-23) y panel de componentes por PYME | Tablero O-01…O-04 (RF-25, recortado en Matriz §9.2) |
| Bitácora de auditoría y trazas de agentes | Sincronización de paros sin conexión (RF-13, fuera en Matriz §9.3; el servidor responde 501); persistencia local en web; edición offline de órdenes o aprobaciones |
| | Contratos inteligentes, escrow, pagos |

## 3. Actores y roles

| Rol | Quién | Puede |
|---|---|---|
| R-01 | Administrador de la PYME | Usuarios, máquinas, catálogo, límites; corregir paros; aprobar, editar o rechazar borradores; tablero y bitácora (D-33: reúne los antiguos R-01, R-02 y R-03) |
| R-04 | Técnico | Registrar paros (también sin conexión en Android) |
| R-05 | Operador de plataforma | Operación de la plataforma, sin acceso a datos de negocio |

Cada servicio usa su propia cuenta de servicio con permisos mínimos. Todo lo no permitido está denegado por defecto.

## 4. Arquitectura

### 4.1 Vista por capas

```mermaid
flowchart TB
  subgraph L1["L1 · Cliente"]
    APP["C-01 App Flutter<br/>Android (BD local cifrada) · web"]
  end
  subgraph L2["L2 · Borde"]
    PX["C-02 Proxy inverso<br/>solo /api e /ingesta · TLS · límite de peticiones"]
  end
  subgraph L3["L3 · Núcleo"]
    CORE["C-03 Django + DRF (BFF)<br/>usuarios, roles, PYMES, máquinas, paros,<br/>catálogo, órdenes, aprobaciones, bitácora"]
  end
  subgraph L4["L4 · Microservicios FastAPI (hexagonales)"]
    TEL["C-06 ms-telemetría"]
    PRED["C-05 ms-predicción"]
    AGT["C-04 ms-agentes · LangGraph<br/>AG-01 Supervisor · AG-02 Monitor<br/>AG-03 Diagnóstico · AG-04 Abastecimiento"]
  end
  subgraph L5["L5 · Datos"]
    DB1[("C-07 PostgreSQL núcleo")]
    DB2[("C-08 PostgreSQL telemetría")]
  end
  SIM["C-09 Simulador / CSV"]
  LLM["E-01 Proveedor LLM"]
  LS["E-02 LangSmith"]

  APP --> PX --> CORE
  SIM --> PX
  PX -- "/ingesta" --> TEL
  CORE <--> DB1
  PRED --> CORE
  CORE --> AGT
  TEL <--> DB2
  PRED --> TEL
  AGT --> PRED
  AGT --> TEL
  AGT --> CORE
  AGT --> LLM
  AGT --> LS
```

Reglas de la vista:

- El cliente solo habla con el proxy. El proxy solo publica `/api` (hacia C-03) y `/ingesta` (hacia C-06).
- Los agentes **no tocan bases de datos**: usan herramientas que llaman a las API de C-03, C-05 y C-06.
- Cada microservicio es dueño de su base y de su esquema. Nadie lee la base de otro servicio.
- Toda llamada entre servicios lleva identidad de servicio y el contexto de la PYME.

### 4.2 Estructura hexagonal de cada microservicio

```
servicios/<nombre>/
  src/<paquete>/        # ms_telemetria, ms_prediccion, ms_agentes
    dominio/            # entidades, reglas y casos de uso (casos_de_uso.py). Sin importar frameworks ni E/S
    puertos/            # interfaces (Protocol): repositorios, clientes, herramientas
    adaptadores/
      entrada/          # rutas FastAPI, seguridad, esquemas de entrada y salida
      salida/           # SQLAlchemy, clientes HTTP, LLM, LangSmith, adaptadores de memoria (solo desarrollo)
    arranque/           # configuración, secretos e inyección de dependencias: único lugar donde se unen dominio y adaptadores
  tests/
    unidad/             # dominio y casos de uso con puertos falsos
    integracion/        # API, arranque y adaptadores contra dependencias reales o falsas
    contrato/           # una suite por puerto, contra el adaptador de memoria y el real (TL-2)
```

Reglas: el dominio no importa FastAPI, SQLAlchemy, LangChain ni clientes HTTP. Cambiar de proveedor LLM o de base de datos implica escribir un adaptador, no tocar el dominio.

### 4.3 Estructura propuesta del repositorio

> El agente debe verificar qué existe y proponer lo que falte; no asumir que todo está creado.

```
.
├── README.md
├── docs/
│   ├── MATRIZ_TRAZABILIDAD.md     # fuente de requisitos (RF, RNF, pruebas, decisiones)
│   ├── adr/                       # decisiones de arquitectura, una por archivo
│   └── contratos/                 # OpenAPI de cada servicio
├── app/                           # Flutter (Android y web)
├── nucleo/                        # Django + DRF (C-03)
├── servicios/
│   ├── ms-telemetria/             # FastAPI hexagonal
│   ├── ms-prediccion/             # FastAPI hexagonal
│   └── ms-agentes/                # FastAPI hexagonal + LangGraph
├── simulador/                     # generador de lecturas sintéticas
├── infra/                         # Quadlet, proxy y scripts (Podman rootless)
├── pruebas/                       # ejecutores de pruebas y pruebas de seguridad
└── .github/workflows/ci.yml       # CI (definido, sin ejecutar)
```

## 5. Flujos de datos

### 5.1 Flujo principal: de la lectura a la aprobación

```mermaid
sequenceDiagram
  autonumber
  participant S as Simulador / CSV / dispositivo
  participant PX as Proxy
  participant T as ms-telemetría
  participant P as ms-predicción
  participant C as Core (Django)
  participant A as ms-agentes
  participant H as Persona (Administrador, R-01)

  S->>PX: POST /ingesta (lectura + token de dispositivo)
  PX->>T: reenvía (límite de peticiones)
  T->>T: valida esquema y dispositivo y guarda lectura
  P->>T: lee lecturas recientes (solo por API)
  P->>P: calcula puntaje de riesgo por máquina
  P->>C: crea alerta si supera el umbral
  C->>A: inicia diagnóstico (alerta, PYME)
  A->>A: AG-01 decide la ruta, AG-02 resume y AG-03 diagnostica
  A->>C: herramientas T-xx: consulta paros, catálogo y límites
  A->>C: AG-04 crea borrador de orden (T-05)
  C->>H: notifica borrador pendiente
  H->>C: aprueba, edita o rechaza
  C->>C: registra decisión y bitácora (solo inserción)
  C->>C: actualiza indicadores del tablero
```

Reglas del flujo:

- Una lectura inválida se rechaza (422) y una con token ajeno también (403); ambos rechazos se registran.
- El diagnóstico **cita los IDs** de las lecturas y paros usados. Sin datos suficientes responde «sin evidencia suficiente»; nunca inventa causas.
- El borrador solo usa repuestos del catálogo de la PYME y respeta su límite de monto. Si lo excede, no se crea y se avisa.
- Una orden solo pasa a «aprobada» por un usuario humano autenticado con rol R-01 (Administrador).
- Cada ejecución del grafo termina con estado `completo` o `incompleto` (máx. 10 pasos y 60 s; tope de tokens).

### 5.2 Flujo de paros (fuente del indicador principal)

```mermaid
sequenceDiagram
  participant T as Técnico (R-04)
  participant App as App (Android)
  participant DB as BD local cifrada
  participant C as Core
  T->>App: registra inicio / fin / tipo / causa
  alt hay conexión
    App->>C: POST /api/paros
  else sin conexión (solo Android)
    App->>DB: guarda con UUID y captured_at
    App-->>C: envía al reconectar (reintentos idempotentes)
  end
  C->>C: guarda con received_at y calcula indicadores
```

Reglas de sincronización:

1. Cada paro nace en el dispositivo con un **UUID**; reenviar no crea duplicados.
2. El servidor es la fuente de verdad; la corrección del Administrador (R-01) prevalece.
3. Se guardan `captured_at` (dispositivo) y `received_at` (servidor); el downtime se calcula con `captured_at`.
4. Si un paro se cierra dos veces, se acepta el primer cierre válido y se registra la discrepancia.
5. Si el reloj del dispositivo difiere del servidor más de 5 minutos [propuesta] en la última sincronización, el registro se marca para revisión del Administrador (R-01) antes de entrar a los indicadores.
6. Sin conexión solo se **escribe** el registro de paros y se **lee** una caché de máquinas y catálogo. No se aprueba ni se edita nada más.
7. En web no se persisten datos operativos; solo hay sesión en memoria.

### 5.3 Definiciones que no deben reinterpretarse

- **Paro no planificado:** una máquina programada para producir está detenida por una falla que no estaba en el programa del día anterior, con inicio y fin registrados. Un paro sin fin está *abierto* y no cuenta hasta cerrarse.
- **Alerta:** registro creado por ms-predicción cuando el riesgo de una máquina supera su umbral.
- **Borrador de orden:** orden en estado `borrador`, sin efecto fuera del sistema.
- **Intervención humana:** editar, rechazar o crear a mano una orden. Aprobar sin cambios **no** cuenta.

## 6. Contratos y modelo de datos (resumen)

**Entidades del núcleo:** PYME, Usuario(rol), Máquina, Umbral, Paro, Repuesto(catálogo), Alerta, Diagnóstico, Orden(borrador→aprobada | rechazada), Aprobación, EntradaDeBitácora.

**Estados de Orden:** `borrador` → `aprobada` | `rechazada`. Una edición crea una nueva versión del borrador, no sobrescribe el historial.

**Campos críticos**

| Registro | Campos |
|---|---|
| Paro | máquina, inicio, fin, tipo (planificado / no planificado), causa, UUID de cliente, `captured_at`, `received_at` |
| Lectura | dispositivo, máquina, marca de tiempo, valores de condición |
| Alerta | máquina, puntaje, umbral, marca de tiempo |
| Diagnóstico | IDs de lecturas y paros citados, causa probable, estado |
| Borrador | repuesto del catálogo, monto, alerta de origen, estado |
| Aprobación | usuario, fecha, decisión, si hubo edición |

**Contratos entre servicios:** cada servicio publica su OpenAPI en `docs/contratos/`. El cambio de un contrato requiere actualizar el documento y las pruebas de integración del consumidor en el mismo cambio.

**Herramientas de agentes** (únicas vías de acción):

| ID | Hace | Prohibido |
|---|---|---|
| T-01 | Consultar lecturas recientes | Escribir |
| T-02 | Consultar el riesgo de la máquina (C-05) | Escribir |
| T-03 | Consultar el historial de paros (C-03) | Escribir |
| T-04 | Consultar catálogo y límites | Escribir |
| T-05 | Crear **borrador** de orden | Aprobar, enviar, pagar |

## 7. Reglas de diseño que todo cambio debe respetar

**Seguridad y datos**
- Denegar por defecto; permisos mínimos por rol, cuenta de servicio, herramienta y contenedor.
- Aislamiento por PYME en cada consulta: acceder a recursos de otra PYME devuelve 404.
- Secretos solo como secretos de Podman o variables de entorno inyectadas; nunca en código, notebooks ni imágenes.
- Validar toda entrada en el borde del servicio; rechazar lo que no cumpla el esquema.
- Tratar como no confiable cualquier texto que llegue a un agente (lecturas, causas de paro): no puede alterar las herramientas que se usan.
- A LangSmith y al LLM solo van IDs y datos técnicos; los datos personales se enmascaran antes de la traza.
- La bitácora de auditoría es **solo inserción**.
- Base local de la app: archivo SQLite cifrado, clave generada en el dispositivo y guardada en el almacén seguro del sistema; esquema versionado con migraciones probadas.
- Contenedores sin root, sistema de archivos de solo lectura y sin capacidades añadidas.

**Calidad**
- Dominio puro y probado sin frameworks; adaptadores probados contra dependencias reales.
- Cada requisito tiene al menos una prueba trazable; un requisito sin prueba no se considera terminado.
- Versiones fijadas con archivos de bloqueo; modelo LLM con nombre y versión explícitos.
- Observabilidad: logs estructurados con ID de correlación entre servicios; trazas de agentes completas.

## 8. Tecnologías

| Capa | Tecnología |
|---|---|
| App | Flutter (Android y web); Drift sobre SQLite cifrado en Android |
| Núcleo | Python, Django, Django REST Framework |
| Microservicios | Python, FastAPI, SQLAlchemy, Pydantic |
| Agentes | LangGraph, LangChain, LangSmith |
| Datos | PostgreSQL (una base por dominio) |
| Predicción | ML clásico (p. ej., scikit-learn); no aprendizaje profundo |
| Infra | Podman rootless, proxy inverso con TLS |
| Pruebas | pytest, Locust, pruebas de widget e integración de Flutter, análisis estático y de dependencias |

## 9. Cómo planificar los slices

Un **slice** es un recorrido vertical mínimo que atraviesa las capas necesarias, se puede demostrar de punta a punta y deja pruebas verdes. Evita planificar por capas ("primero todo el backend").

**Qué debes entregar (en un archivo `docs/plan-slices.md`, no código):**

1. Un inventario breve de lo que **ya existe** en el repositorio (verificado con comandos, no supuesto).
2. La lista ordenada de slices con, para cada uno:
   - objetivo y valor demostrable en una frase;
   - componentes y requisitos que toca;
   - dependencias con otros slices;
   - criterios de aceptación **verificables** (comando o prueba);
   - riesgos y qué se decide si falla;
   - esfuerzo estimado en rangos (S/M/L) y la suposición detrás.
3. El camino crítico y qué slices pueden hacerse en paralelo.
4. Las decisiones abiertas que bloquean cada slice y quién debe cerrarlas.
5. Un orden de recorte: qué slice se sacrifica primero si falta tiempo.

**Criterios de ordenamiento**
- Primero lo que reduce incertidumbre técnica alta (agentes con LLM, sincronización offline, cifrado local).
- Los slices que producen datos para medir (paros e indicadores) deben estar listos **antes** del seguimiento con la PYME.
- La aprobación humana y la bitácora entran en cuanto exista una orden, no al final.
- Seguridad y aislamiento por PYME se construyen con el primer endpoint, no se agregan después.

**Definición de terminado (aplica a todo slice)**
- Pruebas unitarias del dominio y de integración de los adaptadores nuevos, pasando.
- Contrato OpenAPI actualizado si cambió una API.
- Una prueba de denegación para cada permiso nuevo y una de acceso cruzado entre PYMES si hay datos por PYME.
- Sin secretos en el repositorio; análisis estático y de dependencias sin hallazgos críticos o altos.
- Demostración reproducible con un comando documentado.
- Entrada en `docs/adr/` si se tomó una decisión de arquitectura.

### Candidatos de slices (punto de partida; ajústalos)

| Slice | Resultado demostrable | Requisitos | Componentes |
|---|---|---|---|
| S0 · Esqueleto y entorno | Contenedores arrancan; cada servicio responde `/salud`; proxy solo publica `/api` e `/ingesta` | RNF-02, RNF-05, RNF-09 | C-02 y los esqueletos de C-03 a C-06 |
| S1 · Identidad y aislamiento | Un usuario inicia sesión y solo ve datos de su PYME; acceso cruzado da 404 | RF-01, RF-02, RNF-03 | C-03, C-01, C-07 |
| S2 · Ingesta de lecturas | El simulador envía lecturas; las inválidas se rechazan y se registran | RF-04 | C-09, C-06, C-08 |
| S3 · Paros e indicadores | Un técnico registra un paro; el tablero muestra downtime, MTBF, MTTR y disponibilidad iguales a un cálculo manual | RF-05, RF-10 | C-01, C-03 |
| S4 · Riesgo y alertas | Una lectura que supera el umbral crea una alerta dentro del tiempo objetivo [meta propuesta] | RF-06 | C-05 |
| S5 · Diagnóstico por agentes | La alerta dispara un diagnóstico que cita IDs o responde «sin evidencia suficiente»; traza visible sin datos personales | RF-07, RNF-06, RNF-07 | C-04 (AG-01 a AG-03), E-01, E-02 |
| S6 · Borrador y aprobación humana | AG-04 crea un borrador del catálogo y dentro del límite; solo el Administrador (R-01) lo aprueba; todo queda en bitácora | RF-08, RF-09, RF-11 | C-04, C-03, C-01 |
| S7 · Registro de paros sin conexión (Android) | Paros registrados en modo avión se sincronizan sin duplicados; la BD local no se abre sin la clave; la migración n→n+1 conserva datos | RF-13 [propuesto] | C-01, C-03 |
| S8 · Notificaciones y endurecimiento | Aviso de borrador pendiente; análisis de seguridad, carga y flujo E2E completos | RF-12, RNF-04 | transversal |

Los identificadores RF/RNF/P-xx provienen de `docs/MATRIZ_TRAZABILIDAD.md`. Si algo difiere, **prevalece la Matriz**; registra la discrepancia en lugar de resolverla en silencio.

## 10. Decisiones abiertas que condicionan el plan

Dos decisiones del listado original ya están cerradas; se conservan marcadas como resueltas.

- **Resuelta (D-05):** E-01 es NVIDIA NIM con cadena de fallback; smoke real verificado el 2026-11-23 (ADR 0028, D-28/D-32). La opción autoalojada del ADR 0019 queda descartada: D-32 (GPU) sin confirmar.
- **Resuelta (LangSmith):** E-02 queda fuera de producción; RNF-06 se cumple con `TrazadorEnLog` y enmascarado previo de datos personales (ADR 0028, Matriz §9.3).
- Biblioteca de cifrado local: SQLite3 Multiple Ciphers (recomendada por Drift para apps nuevas) o SQLCipher; decidir con una prueba de concepto en S7.
- Umbrales de riesgo por máquina y criterio de «alerta confirmada» (se calibran con datos del simulador y luego con la PYME).
- Tope de gasto de llamadas al modelo y de trazas.
- Catálogo y límites de monto de la PYME participante.

## 11. Comandos

> Completa esta sección a medida que los slices los hagan reales. Un slice no está terminado si su comando de demostración no está aquí.

```bash
infra/scripts/construir.sh proxy nucleo ms-telemetria ms-prediccion ms-agentes simulador  # imágenes
infra/scripts/secretos.sh && infra/scripts/instalar.sh                                   # secretos y Quadlet
infra/scripts/migrar-nucleo.sh && infra/scripts/migrar-telemetria.sh                     # migraciones
pruebas/ejecutar_nucleo.sh                                  # pruebas de C-03
pruebas/ejecutar_nucleo.sh tests/test_e2e_recorrido.py       # recorrido E2E en backend
pruebas/ejecutar_servicio.sh ms-telemetria                  # idem ms-agentes, simulador
pruebas/ejecutar_servicio.sh ms-prediccion                  # red neuronal y correlación con la rampa
pruebas/contratos_congelados.sh                             # contratos sin deriva
pruebas/seguridad/p_s09_puertos.sh                          # P-S09 (también p_s12_contenedores.sh)
(cd app && flutter test)                                    # pruebas de la app
infra/scripts/contrato.sh                                   # exporta el OpenAPI de C-03
infra/scripts/alta-simulador.sh sim-01 <pyme_id> <maquina_id>  # token del simulador; luego: systemctl --user start simulador
```

Métricas y límites del modelo de riesgo: `docs/calidad/model-card.md`.

Detalle de operación, redes y pipeline de CI propuesto: `docs/arquitectura/devops.md`.

## 11.1 Documentación de arquitectura

| Documento | Contenido |
|---|---|
| `docs/MATRIZ_TRAZABILIDAD.md` | Requisitos, trazabilidad, OWASP, privilegio mínimo, decisiones (manda en caso de conflicto) |
| `DESIGN.md` | UI/UX de la app: navegación, tokens, pantallas, accesibilidad |
| `docs/arquitectura/datos.md` | ERD, diccionario de datos, entradas, retención y clasificación |
| `docs/arquitectura/apis.md` | Catálogo de APIs de C-03 y los tres microservicios, autenticación entre servicios |
| `docs/arquitectura/flujo-de-datos.md` | DFD con fronteras de confianza y modelo de amenazas STRIDE |
| `docs/arquitectura/devops.md` | Construcción, despliegue Quadlet, operación y pipeline de CI |
| `docs/calidad/iso25010.md` | ISO/IEC 25010 como marco: características, CQ, umbrales y estado |
| `docs/README.md` | Índice completo y estado de la documentación frente al código |
| `docs/arquitectura/c4.md` | Contexto y contenedores (C4) |
| `docs/arquitectura/frontend.md` | App Flutter: capas, datos locales, sincronización, MASVS |
| `docs/arquitectura/seguridad-por-diseno.md` | Principios, fronteras y registro de riesgos residuales |
| `docs/seguridad/owasp.md` | Evidencia de seguridad por prueba y lista OWASP |
| `docs/calidad/iso25012-25040.md` | Calidad de datos y proceso de evaluación |
| `docs/deuda-tecnica.md` | Registro único de deuda técnica con evidencia, norma y criterio de aceptación |
| `docs/adr/` | Decisiones de arquitectura |

## 12. Límites de este documento

- Describe el diseño objetivo; las metas marcadas [propuesta] o [meta propuesta] son puntos de partida sin medición previa.
- No sustituye a la Matriz de trazabilidad: en caso de conflicto, la Matriz manda.
- Los nombres de rutas, carpetas y herramientas son una propuesta; el agente debe confirmar contra el repositorio real antes de planificar.