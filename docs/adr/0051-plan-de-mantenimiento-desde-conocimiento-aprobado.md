# El Plan de mantenimiento combina fecha de compra, riesgo y conocimiento aprobado

Estado: aceptada (2026-12-04). Extiende el ADR 0037.

**Contexto.** La app ya calcula una sugerencia por intervalo desde `fecha_compra` o último Paro planificado, ajustada por Nivel de riesgo. El conocimiento minado permite sustituir el intervalo por defecto por tareas del fabricante, pero solo si R-01 las aprobó. El usuario pidió “predicción”; el sistema no mide probabilidad de falla y no debe decirlo.

**Decisión.**
1. El resultado visible sigue siendo **Mantenimiento sugerido** (`CONTEXT.md`). No es probabilidad calibrada de falla.
2. La fecha base es `max(fecha_compra, fin del último Paro planificado)`. Para cada tarea aprobada se aplica el intervalo de la Ficha de modelo y el factor de riesgo vigente (alto 0.5, medio 0.75, bajo 1).
3. La marca y el modelo deben coincidir exactamente con la Máquina. No se reutiliza el Manual de otro modelo por parecido.
4. Estados explícitos: `al_dia`, `proximo` (≤ 7 días), `vencido`, `sin_fecha_de_compra`, `sin_conocimiento_aprobado`, `sin_contador_de_horas`. Si falta la fecha no se calcula; si la tarea es por horas y no hay horómetro, tampoco.
5. Cada tarea conserva `fuente`, `pagina`, `hash_contenido` y `fecha_verificacion`. Si se usa el intervalo por defecto, se etiqueta como tal y nunca se presenta como dato del fabricante.
6. Se notifica 7 días antes y el día del vencimiento, una sola vez por Máquina, tarea y fecha. Sin fecha o sin conocimiento, se muestra el estado en la app y no se envía notificación.
7. El módulo es determinista y puro; detrás de un puerto queda la posibilidad de un estimador futuro con datos etiquetados y modelo card.

**Riesgo aceptado.** No hay modelo de supervivencia ni aprendizaje. Se compensa con trazabilidad de la fuente y con feedback humano.

**Consecuencias.** Extensión de `FichaDeModelo.mantenimiento`, nuevo módulo de dominio, endpoint de plan, pantalla desde el detalle de Máquina y notificaciones deduplicadas.

**Alternativas descartadas.** Presentar el Puntaje de riesgo como probabilidad; deducir intervalos sin número explícito; aplicar un Manual de otro modelo; programación diaria de recordatorios.
