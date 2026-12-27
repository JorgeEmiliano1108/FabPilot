# DESIGN.md — Diseño de la interfaz móvil del MVP de mantenimiento predictivo

| Campo | Valor |
|---|---|
| Versión | 0.4 |
| Fecha | 23 dic 2026 |
| Autor | Emiliano |
| Alcance | App Flutter (C-01), Android como plataforma principal; web como adaptación (HU-15, prioridad «Could») |
| Fuentes | `MATRIZ_TRAZABILIDAD.md` §9.5 (autoridad para alcance y estado), Plan de desarrollo (requisitos), este documento y `tokens.dart` (UI), ADR-0041 (jerarquía), guía UI/UX de J. P. Henderson (2024) |
| Marcas | **[Supuesto]** = decisión de diseño que la Matriz no define |

Este documento dice **cómo se ve y cómo se comporta** la app. Qué hace el sistema vive en la Matriz y no se repite aquí: cada pantalla cita sus requisitos por ID.

> **Estado.** Las pantallas descritas en §1–§13 son las que la app tiene hoy; lo marcado como **pendiente** aún no existe. El rediseño decidido en el ADR 0066 y su avance están en §14. Los recuentos de pruebas viven en la Matriz y en `docs/calidad/`.

> **Nomenclatura (ADR-0041).** Los identificadores oficiales son P-01 a P-29. Los nombres P1…P7 de este documento y las rutas del código son **alias**; la correspondencia completa está en §8.1. No se renombran archivos, clases ni rutas solo por el alias.

---

## 1. Principios de diseño

| # | Principio | Cómo se aplica | Base |
|---|---|---|---|
| 1 | Claridad antes que ornamento | Una acción principal por pantalla; lo secundario, separado y menos prominente | Carga cognitiva (guía, p. 76–77) |
| 2 | Nunca solo color | Todo estado de riesgo o de dominio usa color + icono + texto | WCAG 1.4.1; daltonismo (guía, p. 118) |
| 3 | Estado siempre visible | «Actualizado hace 4 min», «Pendiente de envío», progreso del diagnóstico | Heurística 1 (guía, p. 80) |
| 4 | El humano decide | Ningún diseño presenta un borrador como compra hecha; aprobar y rechazar pesan igual | RF-09; patrones oscuros (guía, p. 111) |
| 5 | Pensado para planta | Objetivos grandes, una mano, poco texto, mínimo de formularios | CQ-04 |
| 6 | Degradar con elegancia | Sin conexión, la función central de R-04 sigue; lo demás pasa a solo lectura explicada | RF-13; guía p. 130 |
| 7 | Accesible por defecto | WCAG 2.2 AA, TalkBack, texto escalable al 200 % | ISO 25010: capacidad de interacción |
| 8 | La Decisión surge de las otras cinco mentes | una acción principal, vocabulario del glosario, estado visible y tono neutral | Whalen, *Design for How People Think* (ADR 0047) |

### 1.1 Rejilla de las seis mentes (ADR 0047)

Whalen describe seis procesos: **Vision, Wayfinding, Language, Memory, Decision, Emotion**. La Decisión aparece cuando los otros cinco funcionan; si el usuario no ve, no sabe dónde está, no entiende las palabras, no recuerda el patrón o está bloqueado emocionalmente, no decide bien. Se usa como rejilla de aceptación, no como pantalla nueva:

| Mente | Cómo se verifica |
|---|---|
| Vision | Jerarquía causa → evidencia → ficha; contraste; nunca solo color |
| Wayfinding | Título con la Máquina, flecha atrás y ruta desde la notificación |
| Language | Solo términos de `CONTEXT.md`: «causa probable», «Borrador», «sin evidencia suficiente» |
| Memory | El chip y la evidencia persisten al recargar; same pattern en todas las pantallas |
| Decision | Una acción principal por pantalla; aprobar y rechazar pesan igual |
| Emotion | Tono neutral en «sin evidencia» y «en proceso»; sin urgencia ni culpa |

Wayfinding y Memory se cubren con widget tests; Vision, Language, Decision y Emotion se revisan en la prueba de usabilidad.

---

## 2. Usuarios y tareas

| Rol | Contexto de uso | Tarea principal (pasos) | Meta |
|---|---|---|---|
| R-04 Técnico | En planta: ruido, prisa, guantes, una mano | Registrar paro: máquina → tipo → causa → guardar. Cerrar paro: abrir diálogo → confirmar | Registro sin ayuda la primera vez (CQ-04) |
| R-04 Técnico (decide) | Sentado, decide con calma | Atender alerta: alerta → causa y evidencia → borrador → decidir | Botón de decisión a 3 toques desde Hoy |

Datos aislados por empresa: el nombre de la PYME aparece siempre en el menú y nunca se muestran datos de otra (RF-02).

---

## 3. Arquitectura de información y navegación

### 3.1. Patrón de navegación

La app combina tres elementos, cada uno con una sola función:

| Elemento | Función | Cuándo aparece |
|---|---|---|
| **Barra inferior** (navigation bar) | Destinos **principales** de la tarea del rol | Solo si el rol tiene entre 3 y 5 destinos (Material 3) |
| **Menú hamburguesa** (cajón lateral, navigation drawer) | Contenido **secundario**: perfil, ayuda, preferencias, cerrar sesión | En pantallas de nivel superior, icono a la izquierda de la barra superior |
| **Barra superior** (top app bar) | Título de la pantalla, hamburguesa o flecha atrás, acciones de contexto (campana, búsqueda) | Siempre |

**Decisión de diseño.** El menú hamburguesa se usa para lo secundario, y las tareas frecuentes quedan en la barra inferior. La guía describe el cajón como un panel oculto por defecto que ahorra espacio (p. 101), y la regla de reconocer en vez de recordar (heurística 6) desaconseja esconder las acciones que se usan todo el día. Por eso el técnico no tiene que abrir el cajón para registrar un paro ni para decidir un borrador.

Reglas:
- Los destinos principales **no se repiten** en el cajón.
- En pantallas de detalle y formularios, la hamburguesa se reemplaza por la **flecha atrás** y la barra inferior se oculta.
- El botón atrás del sistema vuelve a la pantalla anterior desde una pantalla de detalle; desde otro destino vuelve a la pantalla inicial del rol y, desde ella, sale de la app sin pedir confirmación (ADR 0066, retroceso predictivo).
- El icono de hamburguesa mide 56 × 56 dp, lleva la etiqueta de lectura «Abrir menú» y el cajón se cierra con tocar fuera, deslizar o el botón atrás.

### 3.2. Navegación por rol

| Rol | Pantalla inicial | Barra inferior (objetivo) | Barra superior | Cajón (hamburguesa) |
|---|---|---|---|---|
| R-04 | P-28 Hoy | Hoy (P-28) · Máquinas (P-23) · Paros (P-06) · Borradores (P-11) | ☰ · título · 🔔 campana (P-20) | Sí |

- **Navegación vigente desde el 23-dic (ADR 0066):** la barra del Técnico tiene cuatro destinos y arranca en Hoy, que ofrece «Registrar paro» con o sin conexión. El cajón contiene Bitácora, Componentes, Historial, Informe, Tablero y Buzón de recomendaciones; los destinos principales no se repiten en él. En la barra compacta se usan etiquetas cortas; el riel y el cajón conservan la denominación completa.
- **Notificaciones (P-20)** se abren con la campana, con una insignia numérica de no leídas; la ve el Técnico (RF-12).
- La alerta y su diagnóstico se ven en **P-10**; se abre desde **P-28 (Hoy)**, P-23 o una notificación, no desde la barra. Matriz §9.2: P-04 quedó fundido en P-10. Se accede también desde Máquinas (Matriz §9.5).
- Con la barra inferior, el destino activo muestra icono relleno + etiqueta; los inactivos, icono con contorno + etiqueta. Etiquetas siempre visibles.

- **Buzón de recomendaciones (RF-35, ADR 0064):** formulario de un solo campo (1000 caracteres, botón de planta). El aviso de quién lo leerá va como texto normal, no como ayuda del campo, para que nunca se corte. R-05 lo lee en la pestaña **Buzón** de su panel: texto, PYME, rol y fecha.

### 3.3. Contenido del cajón

| Zona | Contenido |
|---|---|
| Cabecera | Nombre de la PYME (ej. «Metalmecánica del Bajío S.A. de C.V.»), nombre del usuario y chip con su rol |
| Elementos | Destinos secundarios del rol (§3.2) · **Ayuda** · **Apariencia** (claro, oscuro, sistema) [Supuesto] · **Acerca de** (versión de la app). Los paros sin enviar se ven en la pantalla de Paros, no en el cajón. |
| Pie | **Cerrar sesión**, separado por un divisor; pide confirmar |

No lleva configuración de máquinas, umbrales ni catálogo: se hace fuera de la app.

### 3.4. Adaptación a pantallas grandes (web y tablet)

Según las clases de tamaño de ventana de Material Design 3:

| Ancho | Navegación |
|---|---|
| Menos de 600 dp (compacto, teléfono) | Barra inferior + cajón modal |
| 600 a 839 dp (mediano) | Riel de navegación a la izquierda + cajón modal |
| 840 dp o más (expandido) | Cajón permanente a la izquierda con destinos principales y secundarios |

**Contenido.** Las pantallas de una columna (Paros, Registrar paro, Bitácora, Componentes, Historial, Informe, Tablero, Buzón, Notificaciones y Plan) se limitan a 720 dp; el acceso, a 480 dp. Hoy, Alerta, Borradores y el Hub usan dos paneles desde 840 dp disponibles; Máquinas, más columnas.

**Orden y lenguaje.** Lo que se viene a consultar va primero (en Componentes, el catálogo antes que pedir un manual); ningún valor interno se muestra en crudo, las fechas usan el formato local y un botón apagado dice por qué.

La web solo garantiza P5 y P6 (HU-15, «Could»). No guarda datos operativos (D-09).

---

## 4. Sistema visual (tokens)

Los tokens se definen una sola vez y toda pantalla los reutiliza. Material Design 3, tema claro como principal. Los contrastes se calcularon con la fórmula de WCAG 2.2 (texto ≥ 4.5:1; iconos y bordes ≥ 3:1).

### 4.1. Color — tema claro

| Token | Valor | Uso | Contraste |
|---|---|---|---|
| `primary` | #1F5FA8 | Botón principal, destino activo, enlaces | 6.44:1 sobre blanco |
| `onPrimary` | #FFFFFF | Texto sobre `primary` | 6.44:1 |
| `primaryContainer` / `onPrimaryContainer` | #D6E6F8 / #0D3A6B | Chip de rol, fondos de selección | 9.01:1 |
| `surface` | #F7F9FC | Fondo de pantalla | — |
| `surfaceCard` | #FFFFFF | Tarjetas, diálogos | — |
| `onSurface` | #1B1F24 | Texto principal | 15.70:1 |
| `onSurfaceVariant` | #444B55 | Texto de apoyo | 8.35:1 |
| `outline` | #6B7480 | Bordes de campos y tarjetas | 4.74:1 |
| `error` | #B3261E | Errores y acciones destructivas | 6.54:1 sobre blanco |

### 4.2. Color — estados de riesgo (siempre color + icono + texto)

| Estado | Fondo | Texto | Borde / icono | Icono | Texto del chip | Contraste del texto |
|---|---|---|---|---|---|---|
| Bajo | #E3F4E8 | #17692F | #2E8B4A (4.28:1 sobre blanco) | check en círculo | «Bajo» | 5.93:1 |
| Medio | #FFEFCF | #7A4A00 | #B26A00 (4.24:1 sobre blanco) | triángulo de advertencia | «Medio» | 6.59:1 |
| Alto | #FDE9E7 | #A8201A | #C62828 (5.62:1 sobre blanco) | octágono de alerta | «Alto» | 6.23:1 |

Los tres iconos difieren en **forma**, no solo en color, para personas con daltonismo. Antes de la entrega, revisar las pantallas con una simulación de daltonismo.

### 4.3. Color — tema oscuro (toda la app; claro, oscuro o el del sistema)

| Token | Valor | Contraste |
|---|---|---|
| `surface` | #12161B | — |
| `onSurface` | #E3E7EC | 14.62:1 |
| `onSurfaceVariant` | #B4BCC7 | 9.48:1 |
| `primary` / `onPrimary` | #9CC4F2 / #08305A | 10.02:1 sobre `surface`; 7.33:1 el par |
| `outline` | #8A94A0 | 5.90:1 |
| Riesgo Bajo (fondo / texto) | #143222 / #9BE2B0 | 9.21:1 |
| Riesgo Medio (fondo / texto) | #3A2A08 / #FFD28A | 9.80:1 |
| Riesgo Alto (fondo / texto) | #42130F / #FFB4AB | 9.29:1 |
| `error` | #FFB4AB | 10.70:1 |

### 4.4. Tipografía (Roboto o equivalente)

| Rol | Tamaño / interlineado | Peso | Uso |
|---|---|---|---|
| `headlineSmall` | 24 / 32 sp | Regular | Título de pantalla en cuerpo grande, números del tablero |
| `titleLarge` | 22 / 28 sp | Regular | Barra superior |
| `titleMedium` | 16 / 24 sp | Medium | Títulos de tarjeta y de sección |
| `bodyLarge` | 16 / 24 sp | Regular | Texto de cuerpo (mínimo) |
| `bodyMedium` | 14 / 20 sp | Regular | Texto de apoyo (mínimo) |
| `labelLarge` | 14 / 20 sp | Medium | Botones y chips |

Nada por debajo de 14 sp. El texto escala hasta 200 % sin truncar acciones: las tarjetas crecen en alto y los botones pasan a varias líneas.

### 4.5. Espaciado, forma y elevación

| Elemento | Especificación |
|---|---|
| Cuadrícula | 4 dp; espaciados en múltiplos de 4 (4, 8, 12, 16, 24, 32) |
| Lienzo de referencia | Android 412 × 915 dp |
| Márgenes laterales | 16 dp |
| Objetivo táctil | Mínimo **56 × 56 dp en toda la app**; **64 dp en acciones de planta** (guantes: un dedo con guante contacta 0-7 mm) y 80 dp en las críticas; separación mínima de 8 dp entre objetivos |
| Radios | Tarjetas 16 dp · chips 8 dp · campos 4 dp · botones forma de píldora · diálogos 28 dp |
| Elevación | Tarjetas con borde `outline` de 1 dp y sin sombra; diálogo y cajón con sombra de nivel 3; botón flotante nivel 3 |

### 4.6. Iconografía

| Concepto | Icono (Material Symbols, trazo redondeado) |
|---|---|
| Menú | menu |
| Máquinas | precision_manufacturing |
| Paros | build_circle |
| Borradores | description |
| Tablero | bar_chart |
| Notificaciones | notifications |
| Riesgo Bajo / Medio / Alto | check_circle / warning / report_outlined (octágono) |
| Información | info |
| Sin conexión | cloud_off |
| Pendiente de envío | schedule |

Un solo icono por concepto en toda la app. Los iconos solos llevan etiqueta de lectura; en la barra inferior van siempre con texto.

---

## 5. Catálogo de componentes

| Componente | Especificación | Estados |
|---|---|---|
| **Barra superior** | 64 dp; título `titleLarge`; ☰ o flecha a la izquierda; acciones a la derecha. Segunda línea con el nombre de la PYME en `bodyMedium` | normal, con acción pendiente |
| **Barra inferior** | 80 dp; 3 a 5 destinos con icono y texto; indicador de destino activo | activo, inactivo, con insignia |
| **Cajón** | Ancho 360 dp o 85 % del ancho, el menor; cabecera, elementos de 56 dp, divisor, pie | abierto, cerrado |
| **Tarjeta de máquina** | Nombre, chip de riesgo, «Riesgo 0.82 · avisa desde 0.70», barra con marca del umbral, indicador de alerta o paro abierto | normal, con alerta, con paro abierto, cargando (skeleton) |
| **Tarjeta de borrador** | Repuesto, monto, máquina, antigüedad, chip «Borrador» (nunca «Orden») | pendiente, aprobado, rechazado |
| **Tarjeta de indicador** | Valor `headlineSmall`, unidad, comparación con el mes anterior, icono de información | con datos, sin datos suficientes, cargando |
| **Chip de estado** | Altura 32 dp; icono + texto; colores del apartado 4.2 o del 6 | Ver estados de dominio |
| **Botón principal** | Relleno `primary`, alto 56 dp (64 dp en P3), texto `labelLarge` | habilitado, presionado, deshabilitado, cargando (indicador dentro del botón) |
| **Botón secundario** | Contorno `outline`, mismo tamaño | igual |
| **Botón destructivo** | Texto o contorno en `error`; **separado al menos 16 dp** del principal | igual |
| **Botón flotante** | 64 dp; «Registrar paro» con icono y texto | normal, oculto al desplazar |
| **Campo de formulario** | Etiqueta siempre visible, borde 1 dp, error debajo en `error` con icono, ayuda debajo en `onSurfaceVariant` | vacío, enfocado, con valor, error, deshabilitado |
| **Control segmentado** | Dos opciones, 56 dp de alto, una preseleccionada | selección única |
| **Diálogo de confirmación** | Título, resumen, texto de consecuencia, botón principal y «Cancelar» | normal |
| **Snackbar** | 4 a 5 s con acción «Deshacer» cuando aplica; no cubre la barra inferior | normal |
| **Banner** | Franja bajo la barra superior para «Sin conexión», «Datos desactualizados» | informativo, advertencia |
| **Esqueleto de carga** | Bloques grises con la forma de la tarjeta; sin spinner prolongado | cargando |
| **Indicador de progreso** | Con pasos si se conocen («Enviando 2 de 3»); continuo con mensaje si no («Analizando la alerta… puede tardar hasta un minuto») | determinado, indeterminado |
| **Estado vacío** | Icono, mensaje corto y acción | — |

---

## 6. Estados de dominio (chip único en toda la app)

| Objeto | Estados |
|---|---|
| Riesgo | Bajo · Medio · Alto (apartado 4.2) |
| Paro | **Abierto** → **Cerrado**. En el teléfono (RF-13): **Pendiente de envío** → **Sincronizado**, o **Error de envío** (con «Reintentar») |
| Diagnóstico | **En proceso** → **Completo** · **Incompleto** (con «Reintentar diagnóstico», RNF-07) · **Sin evidencia suficiente** (resultado válido, tono neutral, no es error) |
| Borrador | **Borrador** (pendiente) → **Aprobado** · **Rechazado**; los estados finales no vuelven atrás y bloquean nuevas acciones |
| Sesión | **Activa** → **Vencida** (reautenticar sin perder el trabajo en curso, RF-01) |

---

## 7. Estados globales de cada pantalla

Se definen aquí una vez; las pantallas del apartado 8 solo añaden los suyos.

| Estado | Comportamiento |
|---|---|
| Con datos | Estado principal |
| Vacío | Icono + mensaje que explica por qué + acción posible |
| Cargando | Esqueleto de la forma del contenido (RNF-08) |
| Error | Lenguaje humano: qué pasó y cómo seguir, con «Reintentar». Nunca códigos como 403 o 500 |
| Sin conexión | Banner «Sin conexión». Se muestran los datos guardados, si los hay, con el aviso «Lo que ves puede estar desactualizado» (no promete datos que no estén); lo que necesita servidor se desactiva y explica por qué. R-04 conserva el registro de paros (RF-13) |
| Sesión vencida | Diálogo de reautenticación sobre la pantalla en curso; al volver, el usuario conserva lo que capturaba |

---

## 8. Pantallas

### 8.1. Inventario oficial P-01…P-29 y alias

**Alias** es el nombre que aparece en el código o en versiones anteriores de este documento; el identificador de la primera columna es el único oficial en documentos (ADR-0041). Estado: **Impl.** implementado y ruteado · **Parcial** existe pero incompleto · **No impl.** no existe · **Retirado** fuera del MVP · **Fusionado** absorbido por otro ID.

| ID oficial | Nombre | RF | Alias en código / DESIGN | Estado | Decisión |
|---|---|---|---|---|---|
| P-01 | Iniciar sesión | RF-01, RF-02 | `/inicio-sesion` · P1 | Impl. | Se queda |
| P-02 | Selección de turno y celda | — | — | No impl. | Aspiracional; sin RF, no MVP |
| P-03 | Inicio del Técnico | RF-05 | `/paros` · P3 | Parcial | Se funde en P-06 |
| P-04 | Registrar paro | RF-05 | `pantalla_paros` · P3 | Impl. | Se queda |
| P-05 | Cerrar paro | RF-05 | — | Impl. | Cierre con confirmación y bitácora |
| P-06 | Lista de paros | RF-05, RF-21 | `/paros` · P3 | Impl. | Se queda |
| P-07 | Cola offline | RF-13 | — | Implementada en P3 (sección «Pendientes de envío») | — |
| P-08 | Cola de decisiones | RF-06, RF-08, RF-12 | `/hoy` · P2 | Impl. | Se funde en P-28 |
| P-09 | Lista de alertas | RF-06, RF-07, RF-12 | — | No impl. | Post-MVP |
| P-10 | Detalle de alerta | RF-07, RF-08 | `/alertas/:alertaId` · P4/P5-Alerta | Impl. | Se queda; corregir estados |
| P-11 | Lista de borradores | RF-08, RF-09 | `/borradores` · P5 | Impl. | Se queda |
| P-12 | Decisión de borrador | RF-09, RF-11 | `/borradores` · P5 | Impl. | Confirmación conectada |
| P-13 | Editar borrador | RF-09 | — | No impl. | Post-MVP; backend sí |
| P-14 | Tablero KPI | RF-10 | `/tablero` · P6 | Impl. | Indicadores de RF-10; O-01…O-04 (RF-25) fuera |
| P-15 | Configurar máquinas | RF-03, RF-14 | `/maquinas` · P2 | Impl. | Se parte en P-23/P-24 |
| P-16 | Fichas técnicas | RF-15 | catálogo semilla | Sin UI | Post-MVP |
| P-17 | Catálogo y límite | RF-03, RF-08 | `/componentes` | Parcial | Fusionado en P-27 |
| P-18 | Usuarios y roles | RF-01, RF-02 | — | No impl. | Post-MVP |
| P-19 | Bitácora inalterable | RF-11, RF-20 | `/bitacora` | Impl. | R-04 lee y escribe |
| P-20 | Notificaciones | RF-12, RF-19 | `/notificaciones` · P7 | Impl. | In-app, sin push |
| P-21 | Estados globales | RNF-08, INT-01 | `ui/plantillas` | Parcial | Estado, no pantalla |
| P-22 | Confirmación crítica | RF-09 | `DialogoDeConfirmacion` | Impl. | Usada al aprobar, rechazar y cerrar |
| P-23 | Panel de máquinas y riesgo | RF-03, RF-06 | `/maquinas` · P2 | Impl. | Sustituye P-14 |
| P-24 | Alta/edición de máquina | RF-03, RF-14 | `/maquinas` (formulario) | Parcial | Alta sí, edición no |
| P-25 | Historial de máquina | RF-21 | `/historial` | Impl. | ID nuevo |
| P-26 | Informe técnico | RF-22 | `/informe` | Impl. | ID nuevo |
| P-27 | Componentes y repuestos | RF-23 | `/componentes` | Parcial | Absorbe P-17 |
| P-28 | Hoy: cola de trabajo | RF-06, RF-08, RF-09 | `/hoy` · Hoy | Impl. | ID nuevo |
| P-29 | Hub de Máquina | RF-03, RF-06, RF-07, RF-21, RF-22 | `/maquinas/:id` y sus secciones | Impl. | ID nuevo; maestro-detalle desde 840 dp |

Las fichas P1…P7 que siguen usan el alias antiguo; su equivalencia está en la tabla. Excepciones de cobertura RF → pantalla, con dueño: RF-04 (ingesta, actor externo), RF-10/RF-25 (recortado), RF-18 (CSV sin UI). RF-15 se cumple por catálogo semilla y RF-19 se manifiesta como notificación en P-20.

Cada ficha indica el rol, los requisitos de la Matriz y los elementos de arriba abajo. Los datos de ejemplo son ficticios: PYME «Metalmecánica del Bajío S.A. de C.V.»; máquinas «Torno CNC 03», «Prensa hidráulica 02», «Fresadora 05»; usuarios «Marco Díaz» (técnico), «Laura Ríos» (jefa de mantenimiento), «Iván Soto» (compras); repuesto «Rodamiento 6205-2RS», $1,250.00 MXN; causa «Desgaste del rodamiento del husillo».

### P1 · Inicio de sesión
Roles: todos · RF-01, RF-02 · Sin barra superior ni inferior ni cajón.

1. Nombre de la app.
2. Campo **Correo electrónico** (teclado de correo, autocompletado del sistema).
3. Campo **Contraseña** con mostrar/ocultar (56 dp, etiqueta «Mostrar contraseña»).
4. Botón principal **Iniciar sesión**; enlace «¿Problemas para entrar?» que abre una ayuda con pasos en lenguaje humano. La pantalla no muestra servidor, versión del build ni detalle de errores; el informe técnico se copia solo al pulsarlo («Copiar informe para soporte») y nunca lleva correo ni contraseña.

| Estado propio | Mensaje |
|---|---|
| Credenciales incorrectas | «Correo o contraseña incorrectos.» (nunca cuántos intentos quedan) |
| Cuenta bloqueada | «Tu cuenta está bloqueada por 15 minutos. Intenta de nuevo a las 14:45.» |
| Validación | Correo con formato inválido: «Escribe un correo válido, como nombre@empresa.com» |

Salida: R-04 a Hoy (P-28).

### P2 · Máquinas y nivel de riesgo
Roles: R-04 · RF-02, RF-03, RF-06, RNF-08 · Destino de la barra inferior «Máquinas».

1. Barra superior: ☰ · «Máquinas» · PYME · campana (R-04).
2. Búsqueda, actualizar y chips de filtro: Todos · Alto · Medio · Bajo · Sin dato.
3. **Cuadrícula** de casillas: de 1 a 4 columnas según el ancho y el tamaño de letra. Orden: detenidas, riesgo alto, medio, sin dato, bajo y Modo Básico.
4. Casilla: chip de riesgo (forma, color y texto), nombre, marca y modelo, **«Detenida» o «Con alerta»** (de la cola de Hoy), antigüedad de la lectura y rechazos del día si los hay. Marco de 2 dp: rojo si está detenida; del color del riesgo si es alto o medio.
5. El aviso de Modo Básico va **después** de las casillas.
6. **Registrar máquina** fijo al pie.

Acciones: tocar la casilla abre el Hub (P-29), donde están el puntaje con su barra y «Sin rechazos hoy»; en Modo Básico, «Ver plan».
Estado propio: vacío «No hay máquinas registradas en tu PYME.»

### P3 · Paros (registrar y cerrar)
Roles: R-04 (crea y corrige) · RF-05, RF-11, RF-13, CQ-04 · Destino de la barra inferior «Paros».

**Lista.** Barra superior ☰ · «Paros» · PYME. El paro **abierto** va arriba y destacado, con su causa y con botón grande «Cerrar paro» (64 dp). Luego los paros recientes con chip de estado, máquina, tipo, inicio y duración. Botón fijo inferior **Registrar paro**.

**Formulario «Registrar paro»** (pantalla de detalle `/paros/nuevo`, título «Nuevo paro»: flecha atrás y sin barra inferior). Una sola pantalla, sin pasos, cada paso extra va contra CQ-04:

| Campo | Comportamiento |
|---|---|
| Máquina | Selector con búsqueda (el teclado se abre solo con más de 6 máquinas); obligatorio. Viene elegida la del último paro, con el aviso «La del último paro», salvo que esa máquina siga detenida |
| Tipo | Control segmentado «No planificado» (preseleccionado) / «Planificado» |
| Causa | Texto corto, obligatorio **[Supuesto]**; debajo, hasta cuatro causas recientes que lo rellenan de un toque |
| Inicio | Ahora, fijado al guardar. Elegir fecha y hora está **pendiente** |
| Fin | No se captura al registrar: el paro queda abierto hasta cerrarlo |

Botones: **Registrar paro** (principal) y **Cancelar**. Los errores se muestran junto al campo y el formulario conserva lo capturado.

**Cerrar paro.** Diálogo con el fin precargado (ahora) y botón «Cerrar paro».

| Estado propio | Comportamiento |
|---|---|
| Vacío | «Sin paros registrados» |
| Guardado | El formulario se cierra y el paro aparece arriba como abierto. No hay «Deshacer»: el servidor no borra paros (ADR 0066) |
| Sin conexión (RF-13) | Banner «Sin conexión. Tu paro se guardó en este teléfono y se enviará al reconectar»; chip «Pendiente de envío» en cada paro sin enviar |
| Al reconectar | Progreso «Enviando 2 de 3»; luego «Sincronizado» |
| Error de envío | Chip «Error de envío» con «Reintentar» |

R-04: puede editar un paro; el detalle muestra «Registrado por Marco Díaz el 25 oct, 14:10» en solo lectura (RF-11).

### P5/Alerta · Alerta y diagnóstico (antes P4)
Rol: R-04 · RF-06, RF-07, RF-08, RNF-07 · Pantalla de detalle (flecha atrás). P4 deja de ser una pantalla separada: el diagnóstico se muestra en la pantalla de borrador (Matriz §9.2). 

1. Encabezado: máquina, chip de riesgo, puntaje contra umbral, fecha y hora de la alerta.
2. Tarjeta **Diagnóstico**: causa probable en una frase y chip de estado.
3. Tarjeta **Ficha del modelo** (solo si R-04 aprobó una ficha): uso previsto y tabla de mantenimiento recomendado con tarea, cada cuánto y próxima fecha calculada. Texto fijo: «Revisado por el Técnico · Fuente citada». Si no hay ficha aprobada, no se muestra la tarjeta ni se inventa contenido.
4. Sección **Evidencia usada**: elementos con ID («Lectura L-20481», «Paro P-318») que se expanden. Texto fijo: «Diagnóstico generado por un asistente de IA».
5. Tarjeta **Repuesto sugerido**, **pendiente**: la pantalla no la tiene. Diseño: repuesto del catálogo y monto, con «Ver borrador de orden»; si el monto supera el límite, «El monto supera el límite de tu empresa. Gestiona la compra manualmente.».

Se lee causa → evidencia → ficha → opinión. Desde 840 dp de ancho disponible la evidencia va en una segunda columna, al lado de la causa.

| Estado propio | Comportamiento |
|---|---|
| En proceso | Indicador continuo y «Analizando la alerta… puede tardar hasta un minuto»; la etapa real del Servicio se muestra como texto («Leyendo datos», «Redactando la causa», «Guardando»). El Diagnóstico existe desde que se crea la Alerta, con estado En proceso (ADR 0048) |
| Sin evidencia suficiente | «No hay datos suficientes para explicar esta alerta», tono neutral |
| Incompleto | Mensaje claro y botón «Reintentar diagnóstico»; el watchdog marca el estado tras 90 s si el Asistente no terminó |

Sin botones de aprobación en esta pantalla.

### P5 · Borradores de orden
Roles: R-04 · RF-08, RF-09, RF-11, RF-12 · Destino de la barra inferior «Borradores».

**Lista.** Tarjetas con repuesto, cantidad, monto, máquina y estado; las pendientes traen **Aprobar** y **Rechazar**. Los filtros por estado están **pendientes**.

**Detalle.** Desde 840 dp de ancho disponible: lista a la izquierda (400 dp) y el borrador elegido a la derecha, que es donde se decide; tras decidir, sigue a la vista con su resultado. En teléfono se decide en la tarjeta de la lista. De la lista siguiente, «Editar» está **pendiente**:
1. Etiqueta fija: «Propuesto por el asistente de IA · Aún no se ha comprado nada».
2. Repuesto del catálogo, cantidad **[Supuesto: editable]**, monto en MXN.
3. **Por qué se propone**, antes de la decisión: causa de la alerta de origen y «Ver alerta»; en dos paneles, también la evidencia. El chip de estado no muestra «Completo»: solo se ve cuando el diagnóstico está en curso, sin evidencia o con error. Bitácora: «Creado por el asistente el 25 oct, 14:05».
4. Acciones: **Aprobar** (principal), **Editar** y **Rechazar** (secundarias, separadas).

| Acción | Comportamiento |
|---|---|
| Editar | Repuesto solo de una lista del catálogo, sin texto libre; cantidad; recalcula el monto |
| Aprobar | Diálogo con repuesto, cantidad, monto y máquina, más «Esta acción quedará registrada con tu nombre.» |
| Rechazar | Diálogo con motivo opcional |
| Resultado | «Aprobado por Laura Ríos el 25 oct, 14:32»; acciones bloqueadas |

| Estado propio | Comportamiento |
|---|---|
| Vacío | «No hay borradores pendientes» |
| Sin conexión | Decisiones desactivadas: «Necesitas conexión para aprobar o rechazar» |
| Sesión vencida al decidir | Reautenticar y conservar el borrador abierto |

Decide el Técnico (ADR 0065). Aprobar y Rechazar tienen el mismo tamaño y fácil acceso. Editar el borrador en la app está **pendiente** (P-13).

### P6 · Tablero de indicadores
Roles: R-04 (solo lectura) · RF-10, RNF-08 · Destino del cajón «Tablero» (`/tablero`). RF-10 se reabrió en la Ola 4; RF-25 (O-01…O-04) sigue fuera. La lista siguiente es el diseño completo; la pantalla actual muestra los indicadores que entrega `GET /api/v1/tablero/`.

1. Filtros: máquina (incluye «Todas») y mes.
2. Tarjeta destacada: **Horas de paro no planificado** (métrica primaria del estudio).
3. Cuadrícula de tarjetas: precisión de alertas (%), MTBF (h), MTTR (h), disponibilidad (%), días entre alerta y llegada del repuesto, borradores aprobados sin edición (%). Cada tarjeta con valor, unidad, comparación con el mes anterior y explicación en el icono de información.
4. Gráfico de tendencia mensual de horas de paro, con valores legibles y texto alternativo.

Estado propio: «Sin datos suficientes para este mes» (sin ceros engañosos). No hay metas ni semáforos de cumplimiento.

### P7 · Notificaciones
Roles: R-04 · RF-12 · Se abre con la campana; pantalla de detalle (flecha atrás). Prioridad media (HU-12, «Should»).

Lista cronológica: «Nueva alerta en Torno CNC 03» (R-04) y «Borrador pendiente de aprobación» (R-04). No leídas resaltadas con indicador, no solo color. Tocar lleva a P5/Alerta o P5. Acción «Marcar todo como leído». El texto no lleva datos sensibles.
Estado propio: vacío «No tienes notificaciones».

### P28 · Hoy (cola de trabajo)
Roles: R-04 · RF-06, RF-08, RF-09, RF-12 · Destino de la barra inferior «Hoy»; barra superior con campana (P-20) y barra inferior. La cola la prioriza el servidor; la pantalla solo pinta.

1. Fecha completa del día.
2. Si quedan paros en el teléfono, «Paros por enviar: N» con acceso a Paros.
3. **Lo primero:** el primer elemento que entrega el servidor, en una tarjeta destacada (radio 28 dp, borde `primary`) con una sola acción de 64 dp: «Revisar alerta», «Revisar borrador», «Ver paros» o «Ver plan». Con letra por encima de 130 %, la acción va justo bajo el título para no quedar fuera de la pantalla.
4. **Después:** el resto, en los grupos **Requiere tu decisión**, **En operación**, **Mantenimiento por fecha de compra** y **En análisis**, como filas compactas. Cada grupo muestra hasta cinco; «Ver todo (N)» lo despliega ahí mismo.
5. Cada elemento dice su origen (sistema, asistente o registrado), su estado y la máquina. La app no reordena la cola.
6. **Registrar paro** fijo al pie, con o sin conexión.
7. Desde 840 dp de ancho disponible: la cola a la izquierda (400 dp) y la alerta elegida a la derecha (la primera, mientras no se elija otra). Sin alertas, una sola columna de hasta 720 dp.

| Estado propio | Comportamiento |
|---|---|
| Vacío | «Todo en orden. Sin alertas ni paros abiertos.» con acción a Máquinas |
| Carga parcial | Banner «Algunas secciones no se actualizaron» y cada grupo con error ofrece «Reintentar» sin tocar los demás |
| Sin conexión | Con una lectura de esta sesión: esa cola con su antigüedad. Recién abierta la app: «No hay conexión» |
| Deslizar hacia abajo | Actualiza los grupos |

### P29 · Hub de Máquina
Roles: R-04 · RF-03, RF-06, RF-07, RF-21, RF-22 · Ruta de detalle `/maquinas/:id`, con flecha atrás y sin barra inferior (DESIGN §3.1).

Secciones por chips: **Resumen**, **Alertas**, **Paros**, **Plan de mantenimiento**, **Historial** e **Informe**. La ruta usa el nombre de la sección (`/maquinas/7/paros`); Resumen es `/maquinas/7`.
- **Cabecera:** nombre, marca y modelo, nivel de riesgo con su chip y acción de refrescar.
- **Resumen:** accesos a cada sección con su conteo (alertas, paros) y los últimos paros cerrados.
- **Alertas / Paros / Plan / Historial / Informe:** la lista o el detalle de esa sección para la máquina elegida, con sus estados de carga, vacío y error.
- Máquina inexistente: «No encontramos esa máquina» con salida a la lista.
- En compacto, las secciones se apilan y se empujan con flecha atrás; desde 840 dp de ancho disponible se muestra lista maestra a la izquierda (320 dp) y detalle a la derecha, con búsqueda de máquina.

---

## 9. Patrones de interacción

| Patrón | Regla |
|---|---|
| Retroalimentación | Toda acción tiene respuesta visible inmediata: estado presionado, progreso o confirmación con el resultado («Borrador aprobado por Laura Ríos, 14:32»), no «Éxito» |
| Prevención de errores | Validar en el campo y explicar cómo corregir. Teclado adecuado por campo. Valores por defecto visibles, editables y confirmados por la persona |
| Confirmación | Las acciones que comprometen dinero o cierran un registro piden confirmación con resumen |
| Salida de emergencia | Cancelar, volver o deshacer siempre disponibles |
| Divulgación progresiva | Primero lo necesario para decidir; el detalle bajo demanda (acordeón, hoja inferior) |
| Reconocer, no recordar | Selectores, recientes y catálogo en lugar de texto libre |
| Gestos | Atajos, nunca la única vía; deslizar para cerrar el cajón tiene su botón |
| Movimiento | Transiciones de 200 a 300 ms; respetar «reducir animaciones» del sistema |
| Notificaciones del sistema | Sin datos sensibles en el texto (OWASP MASVS) |

### Lo que el diseño no hace
- No presenta un borrador como compra hecha; el chip dice «Borrador», nunca «Orden».
- No usa urgencia falsa ni colores alarmistas: el riesgo se comunica con datos.
- No preselecciona opciones que comprometan dinero ni oculta costos.
- No muestra jerga técnica ni de IA («tokens», «prompt», «LLM»).
- No incluye funciones fuera de alcance: envío o pago de órdenes, chat, mapa de planta, configuración de máquinas, iOS, escritorio.

---

## 10. Accesibilidad

| Principio WCAG | Especificación |
|---|---|
| Perceptible | Contraste de texto 4.5:1 y de iconos y bordes 3:1 (apartado 4); color nunca solo; texto alternativo en gráficos e iconos; texto escalable al 200 % |
| Operable | Objetivos de 56 dp (64 dp en P3); orden de foco lógico; sin gestos obligatorios; el cajón y los diálogos devuelven el foco al elemento que los abrió |
| Comprensible | Lenguaje simple en español de México; instrucciones junto al campo; errores que dicen cómo corregir |
| Robusto | `Semantics` en cada elemento interactivo; compatible con TalkBack; etiquetas en español |

**Letra grande (desde el 23-dic, DT-134).** Dos componentes se adaptan en lugar de partir palabras o tapar el contenido:

- **Barra inferior:** sus etiquetas crecen con el texto del sistema solo mientras quepan en una línea. Con cuatro destinos crecen más que con cinco; la pulsación larga muestra el nombre. Es la única excepción al 200 %.
- **Control segmentado:** por encima de 130 % las opciones se apilan.
- **Bitácora:** por encima de 130 % el formulario fijo se sustituye por el botón «Escribir en bitácora», que lo abre en una hoja.

**Pruebas sugeridas tras el diseño:** revisión de contraste, simulación de daltonismo, recorrido de P3 y P5 con TalkBack, y una prueba con tres técnicos para medir CQ-04 (P-E01 y la Sprint Review).

---

## 11. Notas de implementación en Flutter

| Tema | Indicación |
|---|---|
| Tema | `ThemeData(useMaterial3: true)` con `ColorScheme` construido a partir de los tokens del apartado 4; tema oscuro con `ThemeMode.system` por defecto [Supuesto] |
| Navegación | `Scaffold` con `AppBar`, `Drawer` y `NavigationBar` (compacto); `NavigationRail` y `Drawer` permanente según el ancho |
| Control de acceso | El rol llega en el token; la app **muestra solo** lo permitido, pero **no decide permisos**: los decide Django en cada petición (MASVS-AUTH) |
| Estados | Un widget por estado global (carga, vacío, error, sin conexión) reutilizado en todas las pantallas |
| Datos locales | Solo en Android: Drift con base cifrada para paros pendientes y caché (D-09, D-10) |
| Textos | Todos en archivos de localización (`es_MX`); sin cadenas dentro de los widgets |
| Pruebas | `golden tests` de los estados vacío y error de las cuatro pantallas de captura (Hoy, Paros, Alerta y Borradores) en claro y oscuro: 16 imágenes (decisión del 2026-12-10); el resto de estados se verifica con aserciones semánticas, no con píxeles. `integration_test` para el flujo de paro, P-E01, P-E02 y P-E03 |

---

## 12. Trazabilidad de la interfaz

| Requisito | Dónde se resuelve en este documento |
|---|---|
| RF-01 | P1; estado «Sesión vencida» (apartado 7) |
| RF-02 | Cabecera del cajón (3.3); P2 |
| RF-03, RF-06 | P2 (puntaje contra umbral, «actualizado hace X min»); P-28 (cola) y P-29 (Hub de Máquina) |
| RF-05 | P-04/P-05/P-06: cierre con hora fin y confirmación; R-04 corrige por API (`/corregir/`); bitácora por cierre y corrección |
| RF-07, RNF-07 | P5/Alerta (estados de diagnóstico, «Incompleto», «Reintentar») |
| RF-08, RF-09 | P5/Alerta (límite de monto), P5 |
| RF-25 (antes RF-10, duplicado) | P-14 retirado; sustituido por el panel P-23 (Matriz §9.2; ADR 0033) |
| RF-11 | P3 (detalle), P5 (bitácora); la bitácora nunca se edita |
| RF-12 | Campana y P7 (3.2): lista real, badge con `/sin-leer/`; sin push (ADR 0036) |
| RF-20, RF-21 | Bitácora e historial implementados: R-04 escribe y lee; historial filtra por máquina (Matriz §9.5) |
| RF-22 | Informe Markdown visible en app con nota técnica de la bitácora (ADR 0039) |
| RF-23 | P-27: crear, listar y desactivar implementados (R-04); editar sigue fuera en la app aunque el backend lo permite (ADR 0034) |
| RNF-10 / RNF-11 / RNF-12 (`.docx`, nunca definidos) | Se retiran: RNF-10 → RF-08 (límite de monto); RNF-11 → INT-01 (objetivos táctiles); RNF-12 → INT-03/RF-13 (offline). ADR-0041 |
| RF-13 | P3 (estados sin conexión y «Pendientes de envío»); un paro con reloj desfasado se muestra «Por revisar» y el Técnico lo confirma |
| RNF-03 | Navegación por rol (3.2): Técnico (R-04) y Administrador (R-05), ADR 0068 |
| RNF-08 | Esqueletos de carga (apartados 5 y 7); no verificable en 30-nov (Matriz §9.3) |
| MASVS | Sin contraseñas ni tokens visibles; sin datos sensibles en notificaciones (apartado 9) |
| CQ-04 | P3: formulario de una sola pantalla; botones de 56 dp (64 dp en planta) |

---

## 13. Supuestos y pendientes de confirmar

| # | Supuesto | Dónde afecta |
|---|---|---|
| S-1 | (retirado el 23-dic) El número de destinos quedó decidido en el ADR 0066 | 3.2, 14 |
| S-2 | Causa del paro obligatoria | P3 |
| S-3 | Cantidad del borrador editable | P5 |
| S-4 | «Apariencia» (claro, oscuro, sistema) en el cajón | 3.3, 11 |
| S-5 | «Ver borrador de orden» abre directo el detalle del borrador | P5/Alerta, P5 |
| S-6 | (retirado por D-33 y ADR 0065) | 3.2 |
| S-7 | Transiciones de 200 a 300 ms | 9 |

Los pendientes de la Matriz (P7 = HU-12 de prioridad «Should») también aplican a este diseño.
---

## 14. Rediseño «Turno» (ADR 0066)

Destino acordado. Cada etapa, al entregarse, pasa su contenido a §1–§13 y marca su fila.

**Forma de la pantalla inicial.** Hoy: fecha; **Lo primero** (una tarjeta grande con una sola acción); **Después** (lista compacta: forma + color + texto); «Registrar paro» fijo abajo.

**Navegación.** Cuatro destinos (Hoy · Máquinas · Paros · Borradores); Bitácora y el resto en el cajón. Compacto: barra; mediano: riel; expandido: cajón permanente y, en Hoy, Máquinas y Borradores, lista y detalle.

**Forma y movimiento.** Lo principal se distingue por tamaño y contenedor, no por más color: radio 28 dp en la tarjeta destacada, 16 dp en listas; sin sombras. Se respetan «reducir animaciones», los bordes del sistema (edge-to-edge) y el retroceso predictivo. No hay color dinámico.

| Etapa | Contenido | Estado |
|---|---|---|
| 1 | Tres propuestas y elección | Hecha (23-dic) |
| 2 | ADR 0066 y este documento | Hecha (23-dic) |
| 3 | Base visual: radio de tarjetas y aire sobre el paro abierto | Hecha (23-dic) |
| 4 | Un solo módulo de navegación, bordes del sistema y retroceso (los dos paneles llegan en 6–8) | Hecha (23-dic); falta verla en un teléfono |
| 5 | Registrar paro como pantalla propia, última máquina y causas recientes | Hecha (23-dic); falta verla en un teléfono |
| 6 | Hoy: Lo primero y Después; pantalla inicial; cuatro destinos | Hecha (23-dic); falta verla en un teléfono |
| 7 | Alerta y Borradores en dos paneles, también desde Hoy | Hecha (23-dic), con causa y evidencia junto a la decisión |
| 8 | Cuadrícula de Máquinas y Hub partido en archivos (`presentacion/hub/`) | Hecha (23-dic); falta verla en un teléfono |
| 9 | Resto de pantallas | Hecha (23-dic): notificaciones, componentes, bitácora, historial y ancho en tableta; falta verlas en un teléfono |
| 10 | Validación: teléfono, tableta, plegable, TalkBack, daltonismo y tres Técnicos | En curso (23-dic): recorrido en un teléfono (moto g52, Android 13) hecho; faltan TalkBack, tableta o plegable, daltonismo y tres Técnicos |
