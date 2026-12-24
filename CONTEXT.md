# Mantenimiento predictivo (app móvil)

Lenguaje que usa la app Android para PYMES manufactureras. Cada cosa tiene un solo nombre en pantalla, en código y en pruebas.

## Language

### Máquinas y riesgo

**Máquina**:
Equipo de producción de una PYME. Tiene un Modo. En Modo Predictivo tiene puntaje de riesgo y umbral propios; en Modo Básico se mantiene por fecha de compra.
_Avoid_: equipo, activo, unidad

**Modo Básico**:
Estado de una Máquina sin sensores: se mantiene por la fecha de compra y no tiene Puntaje de riesgo. Es una capacidad del producto, no una carencia ni un error.
_Avoid_: Nivel 0, modo degradado, máquina incompleta, sin datos

**Modo Predictivo**:
Estado de una Máquina que envía Lecturas y por tanto tiene Puntaje de riesgo y Nivel de riesgo.
_Avoid_: Nivel 1, modo avanzado, modo IA

**Puntaje de riesgo**:
Número de 0 a 1 que mide qué tan anómalo es el comportamiento reciente de una máquina frente a su operación normal; se recalcula cada 15 min. No es una probabilidad calibrada de falla.
_Avoid_: score, probabilidad, índice

**Umbral**:
Valor de 0 a 1, solo lectura en la app, a partir del cual el puntaje genera una alerta.
_Avoid_: límite (reservado para dinero), threshold

**Nivel de riesgo**:
Bajo, Medio o Alto, derivado del puntaje y el umbral; cada uno tiene un chip único.
_Avoid_: semáforo, severidad, prioridad

**Alerta**:
Aviso que se crea cuando el puntaje de una máquina supera su umbral.
_Avoid_: alarma, incidente, evento

**Notificación**:
Mensaje en la campana de la app que informa de una Alerta, un Borrador o un Mantenimiento sugerido. No es un push del sistema.
_Avoid_: aviso push, push, badge

**Mantenimiento sugerido**:
Recordatorio in-app calculado desde la fecha de compra o el último Paro planificado. Si la Máquina está en Modo Predictivo, el Nivel de riesgo adelanta la fecha. No es una probabilidad de falla.
_Avoid_: servicio, orden de mantenimiento, preventivo programado

### Diagnóstico

**Diagnóstico**:
Explicación de la causa probable de una alerta, generada por el asistente de IA con evidencia citada.
_Avoid_: análisis, predicción, resultado de IA

**Evidencia**:
Lecturas y paros, citados por su ID (L-20481, P-318), y fragmentos de un Manual aprobado, citados por documento y página (M-12#p14), en los que se apoya un diagnóstico.
_Avoid_: fuentes, datos de entrada, manual scrapeado

**Asistente de IA**:
Nombre visible de los agentes que diagnostican y proponen borradores.
_Avoid_: agente, bot, modelo, LLM

**En proceso**:
Estado del Diagnóstico mientras el Asistente de IA trabaja; aún no es un resultado y no se muestra como fallo.
_Avoid_: cargando, esperando, pendiente

**Sin evidencia suficiente**:
Resultado válido del diagnóstico cuando los datos no alcanzan para explicar la alerta.
_Avoid_: error, fallo del diagnóstico

### Turno

**Hoy**:
Cola de lo que el Técnico tiene que atender, en el orden que decide el sistema.
_Avoid_: inicio, tablero, dashboard

**Lo primero**:
El elemento que encabeza Hoy: lo que conviene atender antes que el resto.
_Avoid_: urgente, crítico, alarma

### Paros

**Paro**:
Periodo en que una máquina está detenida, con inicio, fin, tipo y causa.
_Avoid_: parada, falla, incidencia, downtime

**Paro abierto**:
Paro sin fin registrado; aún no cuenta en los indicadores.
_Avoid_: activo, en curso (como estado)

**Pendiente de envío**:
Paro guardado en el teléfono sin conexión que todavía no llega al servidor.
_Avoid_: pendiente de enviar, offline, en cola

### Compras

**Borrador**:
Propuesta de orden de compra de un repuesto que no tiene efecto hasta que una persona la aprueba.
_Avoid_: orden, pedido, compra

**Repuesto**:
Artículo del catálogo de la PYME que puede proponerse en un borrador.
_Avoid_: refacción, pieza, parte

**Límite de monto**:
Importe máximo en MXN por borrador definido por la PYME.
_Avoid_: umbral, tope

**Ficha de modelo**:
Contenido técnico curado de una marca y modelo (uso previsto y mantenimiento recomendado) que el Técnico (R-04) aprueba antes de que el Asistente de IA lo use. No es scraping.
_Avoid_: manual scrapeado, documentación automática, wiki

**Manual**:
Documento técnico del fabricante, obtenido bajo demanda desde una fuente permitida, que R-04 aprueba antes de que el Asistente de IA lo use. Se cita por documento y página; no se confunde con la Ficha de modelo.
_Avoid_: ficha scrapeada, wiki, documentación automática

**Fragmento de conocimiento**:
Parte de un Manual aprobado, de unas 500 tokens, que conserva documento, página, URL y hash. Solo un fragmento aprobado puede aparecer como Evidencia.
_Avoid_: chunk, embedding, vector

**Fuente citada**:
Referencia verificable de la Evidencia: `L-`, `P-`, `F-` o `C-` para datos de la PYME y `M-<documento>#p<n>` para un Manual aprobado. `I-<ingesta>#s<n>` cita un borrador no aprobado solo durante su revisión; nunca es Evidencia de un Diagnóstico.
_Avoid_: link, referencia externa, cita web

**Ingesta de Manual**:
Acción bajo demanda con la que R-04 pide una fuente web permitida. Valida dominio y `robots.txt`, extrae texto a Markdown con procedencia y lo deja pendiente de aprobación. No es scraping ni rastreo automático.
_Avoid_: scraping, crawling, minería automática

**Plan de mantenimiento**:
Lista de tareas con fecha sugerida, estado y fuente, calculada desde la fecha de compra o el último Paro planificado, las tareas aprobadas y el Nivel de riesgo. No es una probabilidad de falla.
_Avoid_: predicción, calendario de fallas, probabilidad

**Conversación**:
Hilo de preguntas y respuestas con el Asistente de IA, anclado a una Alerta, un Mantenimiento sugerido o una Ingesta en revisión. Es de solo lectura: no aprueba, crea Borradores ni paga.
_Avoid_: chat con el agente, bot de compras, asistente que decide

**Pago de prueba**:
Intención de pago creada en sandbox del Borrador ya aprobado por R-04. No mueve dinero real y la interfaz lo dice.
_Avoid_: compra, orden pagada, checkout real

**Bitácora**:
Registro de solo inserción de quién hizo qué y cuándo. La nota técnica más reciente se muestra dentro del Informe técnico.
_Avoid_: historial, log, auditoría (en pantalla)

**Nota técnica**:
Texto breve que el Técnico escribe en la Bitácora para acompañar el Informe técnico de una máquina.
_Avoid_: reporte redactado, comentario, observación

**Administrador de la aplicación (R-05)**:
Persona que cuida la plataforma: crea PYMES y usuarios, registra máquinas y ve el estado de cada componente y su bitácora. No es el dueño de una PYME.
_Avoid_: vigilante, operador de plataforma, superusuario, administrador de la PYME

**Panel operativo**:
Pantalla del Administrador con el estado de los componentes, la bitácora de la plataforma y los formularios de alta. No muestra paros, causas ni montos de las PYMES.
_Avoid_: tablero de indicadores, dashboard de negocio

**Interfaz técnico**:
Vista de ejemplo de la pantalla del técnico que se abre desde el panel, solo para leer, con un botón para volver. No cambia el rol ni ejecuta acciones.
_Avoid_: suplantación, modo técnico, impersonación

### Recomendaciones

**Buzón de recomendaciones**:
Lugar donde el Técnico escribe qué mejoraría de la app. Lo lee solo el Administrador de la aplicación.
_Avoid_: feedback (es la opinión sobre un Diagnóstico o un Repuesto), ticket, soporte

## Relationships

- Una **PYME** tiene de 5 a 50 **Máquinas**; un usuario solo ve las de su PYME
- Una **Máquina** tiene un **Umbral** y un **Puntaje de riesgo** vigente
- Una **Alerta** pertenece a una **Máquina** y tiene exactamente un **Diagnóstico**
- Un **Diagnóstico** cita cero o más **Evidencias**; con cero, su estado es **Sin evidencia suficiente**
- Una **Alerta** origina como máximo un **Borrador**; ninguno si el monto supera el **Límite de monto**
- Una **Alerta**, un **Borrador** y un **Mantenimiento sugerido** pueden originar una **Notificación** en la PYME
- Un **Borrador** propone un **Repuesto** del catálogo y lo decide una persona (el Técnico, R-04)
- Cada decisión sobre un **Borrador** y cada **Paro** deja una entrada en la **Bitácora**
- Una **Ficha de modelo** se aprueba por **R-04** y puede ser citada como **Evidencia** por un **Diagnóstico**
- Un **Manual** se obtiene bajo demanda y se aprueba por **R-04**; sus **Fragmentos de conocimiento** se citan como **Evidencia** con documento y página
- Un **Diagnóstico** en **En proceso** termina en **Completo**, **Incompleto** o **Sin evidencia suficiente**; el primer resultado final gana
- Un **Borrador** aprobado puede originar un **Pago de prueba**, nunca antes de la aprobación

## Example dialogue

> **Dev:** "Si el diagnóstico no encuentra lecturas útiles, ¿muestro un error en la alerta?"
> **Experta:** "No. Es **Sin evidencia suficiente**: un resultado válido. Se muestra en tono neutral y no se crea **Borrador**."
> **Dev:** "¿Y el **Borrador** se puede llamar orden cuando Laura lo aprueba?"
> **Experta:** "En pantalla sigue siendo **Borrador** con estado Aprobado; la app nunca compra nada."
> **Dev:** "Para el técnico sin conexión, ¿el chip dice 'Pendiente de enviar'?"
> **Experta:** "**Pendiente de envío**, igual en todas las pantallas."

## Flagged ambiguities

- "Pendiente de enviar" (P3) y "Pendiente de envío" (estados de dominio) — resuelto: **Pendiente de envío**.
- "refacción" (objetivo del producto) y "repuesto" (pantallas) — resuelto: **Repuesto** en la interfaz.
- "límite" se usaba para el umbral de riesgo y para el monto — resuelto: **Umbral** para riesgo, **Límite de monto** para dinero.
- "probabilidad de falla" (definición anterior del **Puntaje de riesgo**) y detección de anomalías (Matriz §1) — resuelto: el puntaje mide anomalía, no probabilidad; no se muestra como porcentaje de probabilidad (ver ADR de C-05).
- "orden" y "borrador" — resuelto: en la app solo existe **Borrador** (pendiente, Aprobado o Rechazado).
- "notificación" y "alerta" — resuelto: **Alerta** es el evento de riesgo; **Notificación** es el mensaje en la campana. Una Alerta puede generar una Notificación.
- "reporte redactado" y "nota técnica" — resuelto: el informe es Markdown generado; la contribución humana es la **Nota técnica** en la Bitácora.
- "manual scrapeado" y "ficha de modelo" — resuelto: el **Manual** es el documento del fabricante citado por página; la **Ficha de modelo** es contenido curado y aprobado. Ninguno entra sin aprobación de R-04.
- "LangSmith" y "Lanham" — resuelto: LangSmith es una herramienta de trazas en dev/CI; **Lanham** es el marco de evaluación y feedback, no un proveedor.
