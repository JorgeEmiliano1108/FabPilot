# Auditoría unificada 2026-12 · revisión 2

Estado: propuesta para aprobación del responsable. Fecha: 2026-12-11. Baseline: `main@6b81e96` (2026-12-10).
Revisa `docs/10_11_2026_auditoría.md` (histórico) y usa como fuentes de verdad `docs/deuda-tecnica.md` (deuda) y `docs/MATRIZ_TRAZABILIDAD.md` (requisitos). Las rebanadas ejecutables viven en `.scratch/auditoria-2026-12/`.

## 0. Qué cambia respecto de la revisión 1

La revisión 1 proponía seis cortes y 27–37 persona-días. La revisión del responsable pidió tres correcciones: no sobre-ingenierizar la IA en un piloto con datos sintéticos, no refactorizar la app de arriba abajo y no vender una estimación optimista. Esta revisión las aplica.

| Punto de la revisión | Cambio en el plan |
|---|---|
| La evaluación profunda de IA es prematura sin `ground truth` de planta | Los cortes de IA (evaluación con juez, monitoreo de deriva, cortacircuitos) pasan a **diferidos post-piloto** con disparador explícito. Dejan de contar en el esfuerzo del piloto |
| La refactorización de UI puede romper flujos que ya funcionan | Corte 2 se reduce a **DRY de componentes** y a una **barrera que impide crecer** el acoplamiento, sin migración masiva. La migración de providers se hace solo en el módulo que ya se vaya a tocar |
| 27–37 días es optimista | Se separa el esfuerzo **comprometido del piloto** del **diferido**, y se declara el sobrecosto histórico de UI y pruebas con personas |

Lo que **no** cambia: el Corte 0 sigue siendo obligatorio. Un registro que niega lo que el árbol demuestra hace trabajar dos veces al equipo.

## 0-bis. Revisión 3 (2026-12-11): pivote a Modo Básico

El responsable cambió el disparador del piloto: **no hay planta con sensores ni datos reales**. La oferta inmediata es un software de prueba gratuito cuyo único dato de entrada es la fecha de compra. Decisión registrada en `docs/adr/0062-modo-basico-sin-sensores.md`.

| Punto | Cambio |
|---|---|
| Contrato de condición (D3) | Las dos variables (`vibracion_mm_s`, `temperatura_c`) siguen siendo el contrato **de la Lectura**; para la **Máquina** son opcionales. Una Máquina con nombre y fecha de compra es válida |
| Rebanadas 05 y 06 | Se reescriben: 05 pasa a «el Plan nace de la fecha de compra» y 06 a «el Modo Básico se ve como capacidad». Las antiguas 05/06 (ingesta y CSV) se difieren con el disparador por PYME |
| Corte 3 (IA avanzada) | Sigue diferido, ahora con disparador verificable **por PYME**: existe una fila en `lectura` para esa PYME o importó un CSV |
| Terminología | `Modo Básico` / `Modo Predictivo`; se descarta «Nivel 0/1» porque colisiona con `Nivel de riesgo` |
| Esfuerzo | El pivote **reduce** el piloto: no se implementa lógica nueva, se conecta la que ya existía (Plan por defecto, timer, grupo de Hoy, chip) |


## 1. Tesis

La deuda registrada está desactualizada en varios puntos: el código ya resolvió cosas que el registro da por abiertas, y el registro afirma cosas que el código contradice. Ese es el primer hallazgo de la auditoría, no un detalle de forma.

Los huecos reales del piloto no son "más pantallas". Son tres:

1. **Contrato de datos de condición** y calidad visible: hoy el esquema es un supuesto y la app no puede decir si una Máquina está muda.
2. **Frescura del pipeline**: nada verifica que la evaluación de cada 15 min haya producido Puntaje de riesgo y Alerta.
3. **Cierre de UX**: los objetivos de 56/64 dp existen en tokens; falta cobertura, divulgación progresiva y prueba con técnicos.

Y una regla de método: **no toda ausencia es deuda**. Lo declarado fuera de alcance con dueño y motivo es riesgo aceptado (RF-25, RNF-08, push FCM, LangSmith en producción, prueba con técnicos). Lo que el producto necesita, no está y nadie lo declaró, es deuda nueva.

## 2. Método

Se usaron las habilidades de `skills-main/` como método, no como plantilla de código:

| Habilidad | Uso en esta auditoría |
|---|---|
| `improve-codebase-architecture` | *Deletion test* y módulos profundos para decidir qué se extrae en la app y qué no; buscar *seams* reales en vez de refactorizar por estética |
| `grill-with-docs` | Contrastar cada afirmación con `CONTEXT.md`, ADR y Matriz antes de registrarla |
| `diagnose` | Exigir ciclo de reproducción antes de declarar un defecto; un hallazgo sin comando reproducible queda "no verificable" |
| `to-issues` | Convertir los cortes en rebanadas verticales independientes, con HITL/AFK y bloqueos explícitos |

## 3. Reglas de la auditoría

| Regla | Aplicación |
|---|---|
| **Manda el código** | Si el documento y el código difieren, se corrige el documento y se registra la evidencia. Ya es la regla de `docs/arquitectura/datos.md` §4 |
| **Sin evidencia no hay cierre** | Un DT se cierra solo con prueba o medición en `docs/calidad/iso25012-25040.md` §3 (fecha, commit, valor) |
| **No duplicar deuda** | Antes de crear una DT se comprueba si una existente la cubre; si la amplía, se actualiza la fila |
| **Deuda ≠ alcance recortado** | Lo diferido con dueño se registra como riesgo aceptado, no como DT abierta |
| **Ficha de hallazgo** | Afirmación documental · evidencia en código · comando reproducible · veredicto · impacto · criterio de aceptación · dueño · corte |

Veredictos: **confirmada**, **parcial**, **obsoleta**, **no verificable**.

## 4. Validación de la deuda registrada

Filas revisadas contra el árbol en el corte 0. No es la auditoría de las 85 filas: es la muestra que sostiene la decisión de corregir el registro antes de priorizar.

| DT | Lo que dice el registro | Lo que muestra el árbol | Veredicto | Acción |
|---|---|---|---|---|
| **DT-07** | "Sin `X-Request-ID`; el logging estructurado documentado no existe" | `infra/proxy/nginx.conf.tpl:60,86` lo emite y lo propaga; `nucleo/nucleo_comun/correlacion.py:19-26` lo devuelve y lo expone a los registros; `pruebas/seguridad/correlacion.sh` lo comprueba | **Parcial**: la cabecera existe; falta pila viva y formato único | Corregida en el registro; el resto se sigue en DT-82 |
| **DT-12** | "ADR 0003, 0010 y 0016 en propuesta" | 0003 y 0010 siguen en propuesta; **0016 está aceptado desde 2026-11-09** (D-22) | **Parcialmente obsoleta** | Corregida la fila; separar la decisión de su implementación |
| **DT-16** | Sincronización de paros hecha | `nucleo/aplicaciones/paros/vistas.py:209-260`, `test_sincronizacion_de_paros.py:38-51` (estado `duplicado`) | **Hecha** | No reimplementar. `docs/arquitectura/datos.md` §4 aún dice 501 |
| **DT-22** | "Bloqueada (aprobación del ADR 0016)" | El ADR 0016 está aceptado; la implementación de `problem+json` no empezó | **Vigente, mal estado** | Pasa a Abierta |
| **DT-31** | `CLAUDE.md` desfasado; `.scratch/` sin versionar | No existe `CLAUDE.md`; el vigente es `AGENTS.md`. `git ls-files .scratch` devuelve 0 (`.gitignore:67`) | **Confirmada con evidencia corregida** | Corregir ruta; decidir versionado |
| **DT-34** | 9 usos de `meetsGuideline`; faltan 320/700/1280, oscuro, foco y TalkBack | Confirmado; los tokens de 56/64 dp existen | **Vigente** | Es plan de cobertura, no de medidas |
| **DT-37** | "Pendiente: la sincronización por lotes (501) y la alerta con su diagnóstico" | `paros/vistas.py:209` sincroniza; `internos/vistas.py:78-92` crea Alerta y Diagnóstico en una transacción | **Parcial: texto obsoleto** | Corregida; falta decidir atomicidad del lote |
| **DT-43** | "0 componentes compartidos"; ruta `app/lib/nucleo/componentes/` | `app/lib/ui/` tiene 28 archivos: átomos, moléculas, organismos y plantillas | **Abierta por cobertura, no por ausencia** | Corregir evidencia; cerrar cuando P2–P8 usen el catálogo |
| **DT-48** | 443 frente a 8443, bloqueada por D-19 | `apis.md` §1, ADR 0004 y Matriz §9.2 ya documentan 8443 y dejan 443 fuera del piloto | **Decisión de alcance tomada** | Reclasificar como riesgo aceptado de producción |
| **DT-82** | El núcleo emite `ts`, `nivel` y `logger`; los servicios no | Confirmado: `nucleo/nucleo_comun/registro.py` usa `FormatoJson`; `seguridad.py:68` escribe solo el evento | **Vigente** | Unificar formato |
| **DT-03** | Sin ruff, mypy ni cobertura | `ci.yml` ejecuta ruff solo para imports sin usar; no hay mypy ni umbral | **Confirmada** | Mantener; es deuda real de mantenibilidad |

**Hallazgo de segunda vuelta.** `nucleo/aplicaciones/activos/vistas.py:110` justifica `ultima_lectura: None` con una declaración en la Matriz §9.3 que no existe, y `nucleo/tests/test_panel.py:29` la repite. Es el mismo patrón que DT-31: una referencia a un documento que no dice lo que el código cree. Se corrige en la rebanada 07.

**Hallazgo transversal.** `docs/deuda-tecnica.md` fechó la foto el 2026-11-30, pero contiene filas con evidencia del 2026-12-10 y filas que el árbol ya contradice. El propio registro deriva. El corte 0 no reescribe las 85 filas: declara la fecha real de la última verificación completa y deja constancia de las filas corregidas.

## 5. Deuda nueva, ordenada por cuándo se paga

| ID | Hallazgo | Evidencia | Se paga | Prioridad |
|---|---|---|---|---|
| **ND-01** | Páginas que hablan con el repositorio: `pantalla_componentes.dart` lo usa 12 veces y `pantalla_panel.dart` 6; los providers viven en `presentacion/`, contra `docs/arquitectura/frontend.md` | `app/lib/funciones/*/presentacion/` | Corte 2, **solo barrera y DRY** | Media |
| **ND-02** | El registro de deuda no se autoverifica: nada detecta un estado obsoleto salvo tres casos codificados | `pruebas/estado_del_backlog.sh` (DT-19, DT-23, DT-34, DT-84) | Corte 0 | Alta |
| **ND-03** | Calidad de datos invisible: `activos/vistas.py:110` fija `ultima_lectura: None` y su prueba dice que está "declarado no verificable en la Matriz §9.3", pero la §9.3 **no lista ese ítem**; además `rechazo_agregado` se escribe y nadie lo lee | `activos/vistas.py:110`, `test_panel.py:29`, `MATRIZ` §9.3, `ms-telemetria/.../repositorios.py:64` | Corte 1 | Alta |
| **ND-04** | Sin verificación de frescura: `ms-prediccion.timer` dispara cada 15 min, pero nadie comprueba que el Puntaje de riesgo y la Alerta se hayan generado | `infra/quadlet/ms-prediccion.timer`, `nucleo/aplicaciones/observacion/servicio.py` | Corte 1 | Alta |
| **ND-05** | Contrato de condición débil: `MAX_VALORES = 32` es supuesto y `leer_csv` no exige columnas | `ms-telemetria/.../modelos.py:13`, `simulador/.../generador.py` | Corte 1 | Alta |
| **ND-06** | Duplicación de tarjetas: `_borde` en `tarjetas.dart` frente a `Container` ad hoc en `_TarjetaDeHoy`, `_TodoEnOrden` y `pantalla_paros.dart` | `app/lib/ui/moleculas/tarjetas.dart` | Corte 2 | Media |
| **ND-07** | Divulgación progresiva enunciada y no auditada: `DESIGN.md:449` la exige; no hay patrón por niveles en `app/lib/` | `DESIGN.md:449` | Corte 4 | Media |
| **ND-08** | Sin gate de duplicación ni complejidad en CI | `.github/workflows/ci.yml` | Corte 2 | Baja |
| **ND-09** | Traza sin contrato por etapa: `casos_de_uso.py:59-81` informa etapas y una traza final, sin tiempo ni resultado por paso | `ms-agentes/.../casos_de_uso.py` | **Diferido** | Media |
| **ND-10** | Sin evaluación de causa raíz ni aprobación sin edición | `feedback/servicio.py:30-62` | **Diferido** | Media |
| **ND-11** | Sin monitoreo de deriva ni cortacircuitos; el interruptor de DT-44 es global | `grafo_langgraph.py`, DT-44 | **Diferido** | Media |
| **ND-12** | El pipeline puntuaba `0.0` las Máquinas sin Lecturas y escribía una fila «sana» en `pg-riesgo`: ausencia convertida en riesgo bajo | `ms-prediccion/dominio/casos_de_uso.py` | Corte 1 | Alta |
| **ND-13** | El Plan de mantenimiento devolvía `tareas: []` sin Ficha aprobada y el aviso no tenía temporizador: la PYME sin sensores no tenía nada que ver ni nada que recibir | `mantenimiento/vistas.py`, `infra/quadlet/` | Corte 1 | Alta |
| **ND-14** | La app mostraba «Sin dato» y un plan vacío donde debía explicar el Modo Básico; el alta exigía un umbral que el cliente freemium no puede decidir | `pantalla_maquinas.dart`, `pantalla_plan_de_mantenimiento.dart`, `serializadores.py` | Corte 4 | Alta |
**No se reimplementa:** idempotencia de paros (DT-16, probada), objetivos de 56/64 dp (ya en `tokens.dart`), `X-Request-ID` (ya en proxy, núcleo y servicios), atomicidad de Alerta + Diagnóstico (`internos/vistas.py:78-92`) ni el temporizador de cada 15 min (DT-23, con evidencia).

## 6. Cortes

El orden es por dependencia: sin verdad documental no se mide; sin contrato de datos no se puede juzgar la frescura; sin frescura no tiene sentido evaluar la IA.

### Corte 0 · Verdad (obligatorio)

Corregir el registro, el flujo de datos y los ADR cuyo estado contradice la decisión ya tomada. Añadir a `pruebas/estado_del_backlog.sh` las comprobaciones nuevas para que la foto no vuelva a envejecer en silencio.

Salida: 0 estados obsoletos en las filas revisadas, 0 rutas inexistentes, script en verde.

### Corte 1 · Fundación de datos (obligatorio)

Contrato de condición (ADR) → validación en la ingesta con motivo de rechazo → antigüedad real de la última Lectura → panel de válidas frente a rechazadas → job de frescura con aviso al panel → linaje documentado.

Salida: la app puede decir "esta Máquina no reporta desde hace 3 h" y "el 4 % de las Lecturas se rechazó por marca futura"; el pipeline avisa si no evaluó.

### Corte 2 · Robustez mínima (solo lo que duele)

DRY de tarjetas con los goldens como red. Barrera que impide que crezcan las dependencias de página a repositorio: la regla nueva se aplica **solo a código nuevo**, con línea base de las pantallas actuales. La migración de providers se hace en el módulo que ya se toque por otro motivo, no en una campaña.

Salida: la duplicación no crece, el acoplamiento no crece, los goldens siguen verdes.

### Corte 3 · IA (diferido)

Se paga cuando existan Lecturas de planta y una persona que pueda verificar la causa raíz. Disparador: **el piloto lleva 4 semanas con datos reales y hay presupuesto de operación del modelo**. Hasta entonces, solo se mantiene lo que ya existe (citas válidas, utilidad, corrección de repuesto, p95).

### Corte 4 · UX (paralelo al corte 1)

Cobertura de 56/64 dp en 320/700/1280 dp, tema oscuro, foco y TalkBack de P3 y P5; inventario de divulgación progresiva por pantalla; CQ-04 con técnicos. Los tokens ya existen: esto es cobertura y prueba, no rediseño.

### Corte 5 · Cierre

Convertir hallazgos en evidencia: registro actualizado, `iso25012-25040.md` §3, Matriz §8/§9.3, ADR nuevos y recomendación de liberación con riesgos aceptados y dueño.

## 7. Esfuerzo

| Corte | Comprometido en el piloto | Nota |
|---|---|---|
| 0 · Verdad | 3–4 p-d | Documental; no toca código de producción |
| 1 · Datos | 6–9 p-d | Incluye contrato, validación, panel y job |
| 2 · Robustez mínima | 3–4 p-d | DRY y barrera; sin migración masiva |
| 4 · UX | 6–9 p-d | El más volátil: depende de conseguir técnicos |
| 5 · Cierre | 2–3 p-d | Al final de los anteriores |
| **Total piloto** | **20–29 p-d** | |
| 3 · IA (diferido) | 10–14 p-d | No cuenta para el piloto |

Son rangos de orden de magnitud, no compromisos de fecha. La revisión 1 estimó 27–37 para el conjunto; separar lo diferido y admitir el sobrecosto de UI y de las pruebas con personas explica la diferencia. La experiencia del equipo dice que la accesibilidad y las pruebas con técnicos se estiran: por eso el corte 4 lleva el rango más ancho.

## 8. Riesgos

| Riesgo | Mitigación |
|---|---|
| Corregir el registro y que vuelva a envejecer | El corte 0 añade comprobaciones al script; la fecha de la foto pasa a declarar qué se verificó y qué no |
| Falsos positivos sin pila viva | Veredicto "no verificable" con dueño y motivo; `pruebas/ci-local.sh` como red |
| Refactor de UI que rompe flujos | Solo DRY con goldens; la barrera no obliga a migrar; `integration_test` antes de mover nada |
| Deriva del modelo invisible | Se acepta como riesgo declarado del piloto; el disparador del corte 3 lo cubre |
| Scope creep desde el corte de IA | Los cortes 3 no se abren sin el disparador escrito |
| Duplicar deuda | Toda ND se cruza con DT-01…DT-85 antes de recibir ID |
| Dependencias HITL (ADR, técnicos, rotación de clave) | Se agendan desde el corte 0, no al final |

## 9. Decisiones que necesitan ADR

1. Contrato de datos de condición: variables obligatorias, unidades, rangos, nulos, frecuencia y duplicados.
2. Calidad de datos visible: qué se mide, dónde se muestra y con qué umbral.
3. Frescura del pipeline: plazo, a quién avisa y qué se considera fallo.
4. Atomicidad de la sincronización de paros: todo o nada, o resultado por UUID (hoy es por UUID).
5. Riesgos aceptados del piloto: deriva no monitoreada, RF-25 fuera, 443 fuera, prueba con técnicos pendiente.

## 10. Indicadores y criterio de cierre

- 100 % de las filas revisadas en el corte 0 con evidencia y comando.
- 0 estados obsoletos y 0 rutas inexistentes en el registro.
- 100 % de las ND con evidencia, criterio de aceptación y dueño.
- La app muestra antigüedad de la última Lectura y porcentaje de rechazo por Máquina.
- El job de frescura avisa cuando el pipeline no evaluó en plazo, con prueba que lo demuestra.
- Los goldens y la matriz de accesibilidad siguen verdes; la duplicación no empeora.
- Ninguna deuda alta sin dueño o decisión registrada.

## 11. Trazabilidad con el encargo

| Bloque del encargo | Corte | Cómo se cubre |
|---|---|---|
| DRY en UI | 2 | ND-06 y goldens |
| Ley de Deméter | 2 | ND-01 como barrera, no como campaña |
| Idempotencia en paros | 0/2 | DT-16 verificada; no se reimplementa |
| Calidad de datos en origen y validación en ingesta | 1 | ND-05 |
| Métricas de calidad de datos | 1 | ND-03 |
| DataOps, frescura y linaje | 1 | ND-04 |
| Gobernanza y mínimo privilegio | 1 | Dueños de C-03, C-05 y C-06 |
| Batch frente a streaming | 1/5 | Decisión explícita; no se migra |
| Arquitectura de datos y data product del riesgo | 1/5 | `arquitectura/datos.md`, model card |
| Observabilidad del flujo de IA | 0/3 | DT-82 ahora; traza por etapa diferida (ND-09) |
| Métricas de evaluación de agentes | 3 | ND-10, diferido |
| Monitoreo de deriva | 3 | ND-11, diferido |
| Latencia del diagnóstico | 3 | Diferido con el SLO |
| Ergonomía 56–64 dp | 4 | DT-34; tokens ya existen |
| Divulgación progresiva | 4 | ND-07 |

## 12. Rebanadas

Publicadas en `.scratch/auditoria-2026-12/` con el índice en `INDEX.md`. `.scratch/` está excluido por git, así que este PRD es el registro versionado del plan y el índice declara qué rebanadas están activas y cuáles diferidas. Estado al 2026-12-11: 01 y 02 cerradas; el resto listas para tomar; 15, 16 y 17 diferidas.

## 13. Corte 0 ejecutado (2026-12-11)

Rebanadas 01 y 02 cerradas. Cambios:

| Archivo | Cambio | Verificación |
|---|---|---|
| `docs/deuda-tecnica.md` | Fecha de la foto con revisión parcial declarada; DT-07, DT-12, DT-22, DT-31, DT-37 y DT-43 corregidas contra el árbol | `pruebas/estado_del_backlog.sh` en verde |
| `docs/arquitectura/datos.md` §4 | La sincronización de paros deja de describirse como 501 | `nucleo/aplicaciones/paros/vistas.py:209-260` |
| `docs/10_11_2026_auditoría.md` | El aviso histórico aclara que sus afirmaciones de 501 ya no describen el árbol | documento marcado como histórico |
| `pruebas/estado_del_backlog.sh` | Cinco comprobaciones nuevas (DT-07, DT-22, DT-31, DT-37, DT-43) con autoprueba de regresión cada una | salida `todo en orden`, 25 comprobaciones |
| `docs/PRD-auditoria-2026-12.md` | Este plan | — |
| `.scratch/auditoria-2026-12/` | Índice y 17 rebanadas | tracker local (`.scratch/` no está versionado) |

**Hallazgo durante la ejecución.** La comprobación de cierre del script leía el estado con `$NF`, y todas las filas del registro terminan en `|`: el campo leído era el vacío de después de la barra. Durante meses la regla "una deuda se declara hecha solo si su fila nombra la evidencia" no miró el estado de **DT-19** ni el de **DT-23**; el único caso que funcionaba era DT-84 porque su fila no lleva barra final. Corregido con `estado_de()`, que toma el último campo no vacío: DT-19, DT-23 y DT-84 verifican ahora su evidencia de verdad.

Esto refuerza la tesis del corte 0: el mecanismo que debía impedir que el registro envejeciera tenía un punto ciego, y por eso el registro envejeció.

## 14. Lo que este plan no hace

- No reescribe las 85 filas del registro: declara qué se verificó y deja el resto con su fecha.
- No toca código de producción hasta que se apruebe el alcance del corte correspondiente.
- No abre el corte 3 sin el disparador escrito.
- No convierte riesgos aceptados en deuda: RF-25, RNF-08, 443 y la prueba con técnicos siguen con dueño.
