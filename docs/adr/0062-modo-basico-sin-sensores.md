# Modo Básico: el producto funciona sin sensores

Estado: aceptada (2026-12-11). Extiende el ADR 0037 y el ADR 0051.

**Contexto.** La estrategia comercial cambió: para captar PYMES se ofrece un software funcional de prueba gratuita donde el único dato de entrada es la fecha de compra de la Máquina. No hay planta con sensores, ni datos reales de vibración y temperatura, ni posibilidad de pedirlos como condición de uso. El sistema ya sabía calcular mantenimiento desde `fecha_compra` (ADR 0037/0051), pero el Plan devolvía `tareas: []` sin Ficha aprobada, el aviso de mantenimiento no tenía temporizador en `infra/quadlet/`, la cola «Hoy» no incluía mantenimiento y el panel mostraba «Sin dato» como si faltara algo.

El contrato de condición que se fija en el Corte 1 sigue siendo el del modelo entrenado: `VARIABLES = ("vibracion_mm_s", "temperatura_c")` en `ms_prediccion/adaptadores/salida/modelo_red.py`. No se debilita; se vuelve **opcional para la Máquina y obligatorio para la Lectura**.

**Decisión.**

1. **Dos modos, un solo nombre cada uno.** `Modo Básico` (mantenimiento por fecha de compra, sin Puntaje de riesgo) y `Modo Predictivo` (con Lecturas y Puntaje). Se descarta «Nivel 0/1»: `Nivel de riesgo` ya significa Bajo/Medio/Alto en el glosario y dos «niveles» en el mismo producto es una ambigüedad que ya costó una auditoría.
2. **La Máquina es válida sin sensores.** `nombre` es obligatorio; `fecha_compra`, `marca` y `modelo` son opcionales. `umbral` pasa a ser opcional en el alta: el servidor aplica `UMBRAL_POR_DEFECTO = 0.70` (`activos/models.py`). Sigue siendo solo lectura en la app (RF-03).
3. **La Lectura sí exige el contrato completo.** Si una Máquina envía Lecturas, cada una debe traer `vibracion_mm_s` y `temperatura_c`; un vector parcial no es puntuable por el modelo. El contrato de condición (variables, rangos, duplicados, retención) se documenta en el ADR del Corte 1 y solo se aplica a Máquinas Predictivas.
4. **Plan por defecto.** Sin Ficha aprobada, `calcular_plan` emite una tarea «Revisión general» con `origen: "intervalo_por_defecto"` y `fuente` que lo declara. El intervalo es `INTERVALO_MANTENIMIENTO_DIAS` (180 por defecto), ajustado por Nivel de riesgo con los mismos factores del ADR 0051. Sin `fecha_compra`, la tarea queda en `sin_fecha_de_compra` y la app pide registrarla; no se inventa una fecha.
5. **El aviso se ejecuta.** `generar_notificaciones_mantenimiento` corre por timer Quadlet diario (`generar-notificaciones.timer`, 04:23) con el rol de migraciones, igual que `depurar-logs` y `limpiar-tokens`. Es idempotente por `referencia_id`.
6. **Hoy incluye mantenimiento.** La cola lee las Notificaciones de mantenimiento no leídas. Una PYME sin sensores ve trabajo real en su pantalla de inicio en lugar de «Todo en orden» falso.
7. **La IA no puntúa la ausencia.** `EvaluarMaquina` devuelve `None` cuando no hay Lecturas en la ventana; el lote no produce `ResultadoDeRiesgo`, no registra en `pg-riesgo` y no crea Alerta. Antes guardaba `0.0`, que significa «sana» y viola la regla de no confundir ausencia con riesgo bajo (`CONTEXT.md`, DESIGN §6).
8. **El Modo se declara, no se adivina en la UI.** `modo` viaja en el panel y en el Plan. La señal primaria es la última Lectura que C-03 pide a C-06 con SA-01 (`GET /v1/lecturas/ultimas`, DT-86, 2026-12-11); la existencia de una Alerta queda como respaldo histórico si C-06 no responde.

**Limitación declarada.** Si C-06 no responde y la Máquina nunca generó una Alerta, se muestra como Básica aunque tenga sensores. Es el residuo del respaldo, no la regla: con C-06 disponible el Modo se decide por Lecturas. Un interruptor manual no lo resuelve: un interruptor que nadie mantiene miente igual que un campo derivado mal.

**Frescura del pipeline (ND-04, 2026-12-11).** `verificar_frescura` corre cada 15 min y compara la última Lectura activa con el último Puntaje de C-05: si el pipeline no evaluó en 30 min, deja un evento de aviso en el panel del Vigilante y sale con código distinto de 0. No mide `/salud`, que responde aunque el trabajo no se haga. Una Máquina muda no alarma: no tiene nada nuevo que evaluar.

**Disparador del Corte 3 (IA avanzada).** La evaluación de agentes y el monitoreo de deriva siguen diferidos. Se activan **por PYME** cuando ocurra lo primero de: (a) existe al menos una fila en `lectura` para esa PYME, o (b) esa PYME importó un CSV de Lecturas aprobado. Una PYME sin ninguna de las dos sigue en Modo Básico y no paga el coste del pipeline.

**Riesgo aceptado.** El intervalo de 180 días no tiene fuente bibliográfica y ahora es la promesa central del producto. Es configurable por entorno, está marcado como supuesto y se revisa con el primer cliente real; el supuesto, su dueño y su disparador están en `docs/operacion/intervalo-de-mantenimiento.md`.

**Consecuencias.** Sin migración de esquema: `umbral` conserva su columna y su restricción; el valor por defecto se aplica en el serializador. Cambian `mantenimiento/plan.py`, `mantenimiento/servicio.py`, `mantenimiento/vistas.py`, `activos/{models,serializadores,vistas,modo}.py`, `hoy/vistas.py`, `notificaciones/contexto.py`, el pipeline de C-05, la app (Máquinas, Plan, Hoy, Chip) y los textos de `l10n`.

**Alternativas descartadas.**
- Exigir sensores para usar la app: elimina el producto que se quiere vender.
- «Nivel 0/1»: colisiona con `Nivel de riesgo`.
- Un interruptor manual `tiene_sensores`: nadie lo mantiene y miente cuando cambia el hardware.
- Puntuar `0.0` sin Lecturas: convierte la ausencia en «riesgo bajo».
- Aplicar el contrato de condición a Máquinas sin Lecturas: valida un dato que no existe.
