# Mantenimiento predictivo (app móvil)

Lenguaje que usa la app Android para PYMES manufactureras. Cada cosa tiene un solo nombre en pantalla, en código y en pruebas.

## Language

### Máquinas y riesgo

**Máquina**:
Equipo de producción de una PYME que tiene puntaje de riesgo y umbral propios.
_Avoid_: equipo, activo, unidad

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

**Ficha técnica**:
Datos de la Máquina que el Asistente de IA puede consultar: tipo, fabricante, modelo, fecha de puesta en marcha y horas de operación. El número de serie es dato de inventario: no entra en la ficha que ve el modelo.
_Avoid_: especificación, hoja de datos, metadatos

**Componente**:
Pieza instalada en una Máquina, con su marca, modelo, horas al instalar y vida útil. Si no se conoce su contador de horas, no se calcula su desgaste.
_Avoid_: pieza (reservado para Repuesto en compras), insumo, refacción

**Longevidad**:
Cifras calculadas por el sistema —horas de operación, edad, desgaste, vida restante, MTBF y MTTR— a partir de la Ficha técnica, los Componentes y los Paros. El Asistente de IA no las calcula: cuando falta un dato, el valor es desconocido, nunca estimado.
_Avoid_: vida útil estimada, antigüedad aproximada, predicción de falla

### Diagnóstico

**Diagnóstico**:
Explicación de la causa probable de una alerta, generada por el asistente de IA con evidencia citada.
_Avoid_: análisis, predicción, resultado de IA

**Evidencia**:
Lecturas y paros, citados por su ID (L-20481, P-318), en los que se apoya un diagnóstico.
_Avoid_: fuentes, datos de entrada

**Asistente de IA**:
Nombre visible de los agentes que diagnostican y proponen borradores.
_Avoid_: agente, bot, modelo, LLM

**Completo**:
Estado del diagnóstico que propone una causa probable apoyada en evidencia citada y que permite proponer un borrador.
_Avoid_: exitoso, finalizado

**Incompleto**:
Estado del diagnóstico que alcanzó un tope de ejecución o recibió una salida no confiable; no propone causa ni borrador.
_Avoid_: error, fallo, timeout

**Sin evidencia suficiente**:
Resultado válido del diagnóstico cuando los datos no alcanzan para explicar la alerta, aunque existan lecturas o paros.
_Avoid_: error, fallo del diagnóstico

**Cita inventada**:
ID citado por el asistente de IA que no fue devuelto por una herramienta; convierte el diagnóstico en Incompleto.
_Avoid_: alucinación, dato inventado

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

**Bitácora**:
Registro de solo lectura de quién hizo qué y cuándo.
_Avoid_: historial, log, auditoría (en pantalla)

## Relationships

- Una **PYME** tiene de 5 a 50 **Máquinas**; un usuario solo ve las de su PYME
- Una **Máquina** tiene un **Umbral**, un **Puntaje de riesgo** vigente y una **Ficha técnica**; esta última puede estar incompleta
- Una **Máquina** tiene cero o más **Componentes**; cada uno con horas y vida útil propias o con esos datos desconocidos
- La **Longevidad** se calcula en el dominio; si falta el contador de horas o la fecha de puesta en marcha, ese valor es desconocido y el modelo no lo inventa
- Una **Alerta** pertenece a una **Máquina** y tiene exactamente un **Diagnóstico**
- Un **Diagnóstico** tiene exactamente un estado: **Completo**, **Incompleto** o **Sin evidencia suficiente**
- Un **Diagnóstico** cita cero o más **Evidencias**; con cero, su estado es **Sin evidencia suficiente**
- Una **Cita inventada** convierte el **Diagnóstico** en **Incompleto** y no origina **Borrador**
- Una **Alerta** origina como máximo un **Borrador**; ninguno si el monto supera el **Límite de monto**
- Un **Borrador** propone un **Repuesto** del catálogo y lo decide una persona (el Administrador, R-01)
- Cada decisión sobre un **Borrador** y cada **Paro** deja una entrada en la **Bitácora**

## Example dialogue

> **Dev:** "Si el diagnóstico no encuentra lecturas útiles, ¿muestro un error en la alerta?"
> **Experta:** "No. Es **Sin evidencia suficiente**: un resultado válido. Se muestra en tono neutral y no se crea **Borrador**."
> **Dev:** "¿Y el **Borrador** se puede llamar orden cuando Laura lo aprueba?"
> **Experta:** "En pantalla sigue siendo **Borrador** con estado Aprobado; la app nunca compra nada."
> **Dev:** "Para el técnico sin conexión, ¿el chip dice 'Pendiente de enviar'?"
> **Experta:** "**Pendiente de envío**, igual en todas las pantallas."
> **Dev:** "El modelo citó L-99999, que no salió de las herramientas. ¿Lo muestro como Sin evidencia suficiente?"
> **Experta:** "No: es una **Cita inventada**. El diagnóstico queda **Incompleto** y no se crea **Borrador**. **Sin evidencia suficiente** es cuando los datos no alcanzan, no cuando la salida no es confiable."

## Flagged ambiguities

- "Pendiente de enviar" (P3) y "Pendiente de envío" (estados de dominio) — resuelto: **Pendiente de envío**.
- "refacción" (objetivo del producto) y "repuesto" (pantallas) — resuelto: **Repuesto** en la interfaz.
- "límite" se usaba para el umbral de riesgo y para el monto — resuelto: **Umbral** para riesgo, **Límite de monto** para dinero.
- "Cita inventada" frente a "Sin evidencia suficiente" — resuelto: una **Cita inventada** es **Incompleto**; **Sin evidencia suficiente** es un resultado válido cuando los datos no alcanzan.
- "Incompleto" frente a "Sin evidencia suficiente" — resuelto: **Incompleto** llega a un tope o recibe una salida no confiable; **Sin evidencia suficiente** no es un error y se muestra en tono neutral.
- "probabilidad de falla" (definición anterior del **Puntaje de riesgo**) y detección de anomalías (Matriz §1) — resuelto: el puntaje mide anomalía, no probabilidad; no se muestra como porcentaje de probabilidad (ver ADR de C-05).
- "orden" y "borrador" — resuelto: en la app solo existe **Borrador** (pendiente, Aprobado o Rechazado).
