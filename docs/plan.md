# Plan de pago de deuda técnica · 2026-12-18

Estado: propuesta para aprobación del responsable. Rama base: `dt22-problem-json-utc`.
Fuentes: `docs/deuda-tecnica.md` (revisión del 2026-12-18), `docs/PRD-auditoria-2026-12.md`, `docs/MATRIZ_TRAZABILIDAD.md`, `CONTEXT.md`, `docs/adr/`.
Método: skills de `skills-main/` — `improve-codebase-architecture` (oportunidades de profundización), `tdd` (rojo → verde por rebanada vertical) y `to-issues` (rebanadas AFK/HITL con bloqueos). Las tareas ejecutables están en `docs/tareas.md`.

## 1. Diagnóstico

El registro tiene 108 filas: 49 cerradas y 59 abiertas o parciales. Las comprobé contra el árbol el 2026-12-18:

| Afirmación del registro | Comprobación | Resultado |
|---|---|---|
| DT-107: `internos/vistas.py` con 18 clases en 513 líneas | `wc -l`, `grep -c '^class '` | Se confirma |
| DT-106: 13 páginas importan `repositorio_api.dart` | `grep -rl` en `funciones/*/presentacion` | Se confirma (barrera nueva en `capas_test.dart`, sin commit) |
| DT-108: 720 / 562 / 492 / 719 líneas | `wc -l` | Se confirma |
| DT-105: `await restaurar()` antes de `runApp` | `app/lib/main.dart:11` | Se confirma |
| DT-03: ruff solo F/E9, sin mypy ni cobertura; `simulador` sin import-linter | `pruebas/lint.sh`, `*/pyproject.toml` | Se confirma |
| DT-76: `test_arquitectura.py` copiado tres veces | `ls` + `md5sum` (las tres copias difieren solo en el paquete) | Se confirma |
| DT-77: `ok()`/`mal()` repetidos | 14 scripts en `pruebas/` (el registro dice 7) | **Peor de lo que dice la fila** |
| DT-78: `bloqueo.py` lee el entorno al importarse | `MAX_FALLIDOS = leer_int(...)` a nivel de módulo | Se confirma |
| DT-94: embedding sin validar | `repositorio.py:44` trunca a 1024 en silencio (`embedding[:1024]`) | Se confirma: el recorte en silencio es peor que un 500 |
| DT-42: sin `SECURITY.md` | `ls` | Se confirma |
| DT-80: `_evaluar` construido y descartado | `principal.py:51` ahora devuelve `EvaluarMaquina(...)` | **Hay que volver a comprobarla**: puede que la fila esté desactualizada |

Hay trabajo sin commit (DT-106 a DT-108, Ola 5, guarda de cerradas en `estado_del_backlog.sh`). Tiene un defecto: el bloque nuevo quedó **entre el comentario de la autoprueba de DT-84 y su código**.

## 2. Principios del plan

1. **Primero la verdad, después el código.** Un registro que contradice al árbol hace trabajar dos veces (PRD §0). Fase 0 es obligatoria.
2. **Rebanadas verticales con TDD.** Cada tarea empieza con una prueba que falla a través de la interfaz pública (API, widget o script). No se escriben todas las pruebas por adelantado.
3. **Profundizar, no fragmentar.** Partir un módulo solo si la prueba de borrado muestra que concentra complejidad. Cada costura nueva lleva el nombre de un concepto de `CONTEXT.md`.
4. **Barreras antes que migraciones masivas.** Como DT-106: una regla que impide crecer, y la migración se hace al tocar cada función (PRD rev. 2, Corte 2).
5. **No volver a discutir ADR.** Hexagonal (0012), Riverpod (0002), Atomic Design (0022), tokens Ed25519 (0006/0023). Corte 3 de IA sigue diferido (PRD rev. 3).
6. **Cada cierre con evidencia.** Una fila pasa a Hecha solo con su criterio cumplido y la evidencia registrada en `docs/calidad/iso25012-25040.md` §3. Si cambia un contrato, se actualiza `CONGELADOS.md` en el mismo commit.

## 3. Fases

| Fase | Objetivo | Deuda | Tipo | Esfuerzo [Supuesto] |
|---|---|---|---|---|
| 0 · Verdad | Registro coherente y trabajo pendiente en commits | Trabajo sin commit, DT-80, DT-77, DT-60, DT-31 | AFK + 1 HITL | 0,5 d |
| 1 · Seguridad de bajo costo (Ola 5) | Cerrar fallos de entrada y de autenticación baratos | DT-94, DT-93, DT-57, DT-56, DT-97, DT-42, DT-68, DT-69 | AFK | 3–4 d |
| 2 · Verificación | Que una regresión no pase sin verse | DT-03, DT-32, DT-76, DT-77, DT-30, DT-28 | AFK | 3 d |
| 3 · Profundización de arquitectura | Más localidad y más ventaja en las costuras con más defectos | DT-107, DT-27, DT-78, DT-80, DT-106, DT-108, DT-79 | AFK | 4–6 d |
| 4 · Capacidad de interacción | Primer frame inmediato y accesibilidad medible | DT-105, DT-34, DT-53, DT-43 | AFK + HITL | 3 d + sesión con personas |
| 5 · Dependiente del responsable | Lo que exige GitHub, la pila viva, claves o decisiones | DT-01, DT-40, DT-55, DT-09, DT-45, DT-83, DT-85, DT-12, DT-48, DT-87, DT-21, DT-39 | HITL | Según agenda |

Camino crítico: 0 → 1 y 2 en paralelo → 3 → 4. La Fase 5 corre en paralelo y no bloquea a las demás.

## 4. Oportunidades de profundización (fase 3)

1. **El outbox de Diagnóstico frente a las herramientas de C-04** (`internos/vistas.py`). Hoy tres defectos (DT-88, DT-89, DT-104) salieron de un mismo módulo sin costura. Propuesta: separarlo en `internos/outbox.py`, `internos/herramientas.py` y `internos/catalogo.py`. Las URLs, el OpenAPI y la matriz de denegación no cambian. La prueba de interfaz es el contrato congelado.
2. **Los errores de dominio en los puertos de salida** (DT-27). `httpx.HTTPStatusError` e `IntegrityError` cruzan los puertos. Propuesta: cada adaptador los traduce a errores de dominio. TL-4 lo comprueba con import-linter y una prueba de contrato.
3. **La configuración del Bloqueo por intentos** (DT-78). Leer el entorno al importar impide probar umbrales sin recargar módulos. Propuesta: inyectarla al construir. Así la prueba de DT-56 (cuenta + IP) se puede escribir sin trucos.
4. **Las páginas que pasan por providers de su función** (DT-106). La migración va por función (alerta → bitácora → …). Cada una reduce `paginasConRepositorio` y la prueba de widget no cambia.
5. **Los modelos de la API por función** (DT-108). `modelos.dart` (719 líneas) se parte solo cuando se toca la función. Los goldens no deben cambiar.

## 5. Riesgos

| Riesgo | Mitigación |
|---|---|
| Separar `internos/vistas.py` cambia el contrato | `pruebas/contratos_congelados.sh` en rojo bloquea el commit |
| mypy estricto inunda de hallazgos | Empezar en modo gradual solo en `dominio/` de cada servicio; ampliar por PR |
| Umbral de cobertura arbitrario | Fijarlo en la cifra medida hoy menos 1 punto (trinquete), nunca en un número inventado |
| Migrar páginas rompe flujos | Una función por commit, con la prueba de widget y el golden existentes como red de seguridad |
| La Fase 5 se queda sin dueño | Cada tarea HITL nombra la decisión o la acción del responsable que la desbloquea |

## 6. Criterio de cierre del plan

- `pruebas/estado_del_backlog.sh`, `pruebas/contratos_congelados.sh`, `pruebas/ci-local.sh` y `flutter analyze && flutter test` en verde.
- Las fases 0–3 cerradas con evidencia en `iso25012-25040.md` §3. Ninguna fila contradice al árbol.
- `paginasConRepositorio` con menos de 13 entradas, y la lista solo puede encogerse.
- Ninguna fila de Fase 1 abierta.

## 7. Lo que este plan no hace

No implementa la IA del Corte 3 (diferida por PYME, PRD rev. 3). No publica en GitHub ni rota claves: eso lo hace el responsable. No migra la UI de una vez. No crea ADR nuevos salvo los que piden las tareas HITL (D-19, atomicidad del lote).
