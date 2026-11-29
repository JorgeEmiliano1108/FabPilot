# El diseño de Fab — v2 (28-nov-2026)

Versión 2 del documento de diseño de producto. **No es normativo**: la UI normativa vive en `DESIGN.md` y `tokens.dart`; el alcance y el estado viven en `MATRIZ_TRAZABILIDAD.md §9.5`. Esta versión conserva la narrativa visual y de presentación del `El diseño de Fab.docx` original, corrige la paleta, la nomenclatura y las promesas fuera del MVP, y queda versionada en el repo según ADR-0041.

## 1. Filosofía

Minimalismo industrial y ergonomía de piso: una acción principal por pantalla, mucho espacio negativo, lectura rápida bajo iluminación de planta y objetivos táctiles amplios para uso con guantes. El principio rector no cambia: **el asistente propone, el administrador decide**.

## 2. Sistema visual reconciliado

| Aspecto | Valor oficial | Fuente | Antes (v1, `.docx`) |
|---|---|---|---|
| Superficie | `#F7F9FC` | `tokens.dart` | `#F8F9FF` / `#EFF4FF` |
| Tarjetas y diálogos | `#FFFFFF` | `tokens.dart` | `#FFFFFF` |
| Primario | `#1F5FA8` (6.44:1 sobre blanco) | `tokens.dart` | `#0F172A` (casi negro; confunde acción con texto) |
| Texto principal | `#1B1F24` (15.70:1) | `tokens.dart` | `#0F172A` |
| Bordes | `#6B7480` (4.74:1) | `DESIGN.md §4.1` | sin definir |
| Error | `#B3261E` (6.54:1) | `tokens.dart` | — |
| Tipografía | Roboto (o equivalente), 14 sp mínimo | `tema.dart` | Inter |
| Radios | Tarjetas 12 dp · chips 8 dp · campos 4 dp · diálogos 28 dp | `DESIGN.md §4.5` | `ROUND_FOUR` (4 dp) |
| Objetivos táctiles | 48 dp mínimo; 56 dp en P-04/P-05/P-06; 64 dp solo en el CTA de registrar paro | `DESIGN.md §4.5` | 56–64 dp en todas |

**Riesgo (forma + color + texto, siempre los tres):**

| Nivel | Fondo | Texto | Borde / icono | Forma |
|---|---|---|---|---|
| Bajo | `#E3F4E8` | `#17692F` (5.93:1) | `#2E8B4A` | check en círculo |
| Medio | `#FFEFCF` | `#7A4A00` (6.59:1) | `#B26A00` | triángulo |
| Alto | `#FDE9E7` | `#A8201A` (6.23:1) | `#C62828` | octágono (`report_outlined`) |

El rojo único `#D32F2F` de la v1 se retira: sobre `#FDE9E7` da 4.26:1, por debajo de 4.5:1 para texto normal, y no distingue tres niveles de severidad.

## 3. Nomenclatura

Los identificadores oficiales son **P-01 a P-27** (ADR-0041). P1…P7 y las rutas del código son alias; la tabla completa está en `DESIGN.md §8.1`. Cambios principales frente a la v1:

- P-14 (tablero MTBF/MTTR) se retira: RF-25 está fuera del MVP y lo sustituye **P-23 Panel de máquinas y riesgo**.
- P-17 se funde en **P-27 Componentes y repuestos**.
- P-15 se parte en P-23 (panel de lectura) y P-24 (alta y edición de máquina).
- Se añaden P-25 Historial de máquina, P-26 Informe técnico y P-27 Componentes y repuestos, que cubren RF-21, RF-22 y RF-23.
- P-05 Cerrar paro y P-22 Confirmación crítica pasan al MVP de cierre: RF-05 y RF-09 son *Must* y hoy no están implementados en la app.

## 4. Flujos

**Técnico (R-04).** P-01 → P-06 → P-04 → P-05. P-25 y P-26 permiten consultar historial e informe de la máquina; P-19 registra la nota técnica que aparece en el informe. Sin conexión: hoy no hay cola local (RF-13 fuera del MVP, servidor 501); la interfaz no debe prometer “Offline listo”.

**Administrador (R-01).** P-01 → P-23 → P-10 → P-11 → P-12 → P-22. P-27 mantiene componentes y repuestos del catálogo de su PYME; P-19 consulta la bitácora inalterable; P-20 muestra notificaciones in-app con insignia de no leídas.

**Gobernanza.** La IA propone un borrador con evidencia citada y monto en MXN; la aprobación siempre pasa por una persona autenticada, se confirma con resumen y queda en bitácora. Editar no equivale a aprobar; una decisión repetida devuelve 409.

## 5. MVP 30-nov frente a aspiracional

| Capacidad | MVP 30-nov | v2 aspiracional |
|---|---|---|
| Acceso, aislamiento y roles | Sí | Sí |
| Registrar y cerrar paro | Sí (cierre P0) | Sí |
| Cola offline y sincronización idempotente | No (RF-13, 501) | Sí |
| Panel de máquinas y riesgo | Sí (P-23) | Sí + KPIs |
| Lista de alertas con filtros | No | Sí (P-09) |
| Detalle de alerta con evidencia | Sí (P-10) | Sí |
| Lista y decisión de borradores | Sí (P-11/P-12) | Sí |
| Edición de borrador | No | Sí (P-13) |
| Tablero MTBF/MTTR | No (RF-25) | Sí |
| Fichas técnicas con UI de aprobación | No (catálogo semilla) | Sí (P-16) |
| Gestión de usuarios | No | Sí (P-18) |
| Historial e informe técnico | Sí (P-25/P-26) | Sí |
| Notificaciones | In-app (P-20) | Push |
| Navegación | 7/5 real; objetivo 5/3 | 5/3 |
| Dictado por voz y temas | No | Sí |
| Web de administración | Adaptación | Completa |

## 6. Materia de presentación (no alcance)

El guion de 5 a 7 minutos sigue siendo válido con dos actos: el técnico en planta (P-01, P-06, P-04, P-05) y el valor de negocio (P-23, P-10, P-12). Como respaldo para preguntas: P-27 (catálogo), P-24 (umbrales) y P-19 (bitácora). No se presenten como funcionalidades entregadas P-07, P-09, P-13, P-14, P-16, P-18 ni las notificaciones push.

## 7. Trazabilidad y excepciones

Todo RF del MVP tiene al menos una pantalla o una excepción registrada. Excepciones: RF-04 (ingesta, actor externo), RF-10/RF-25 (recortado), RF-13 (fuera del MVP), RF-18 (CSV sin interfaz), RF-15 (catálogo semilla sin pantalla propia), RF-19 (se manifiesta como notificación en P-20). Los identificadores RNF-10, RNF-11 y RNF-12 de la v1 no existen en la Matriz y se retiran: sus significados se cubren con RF-08, INT-01 e INT-03/RF-13 respectivamente (ADR-0041).
