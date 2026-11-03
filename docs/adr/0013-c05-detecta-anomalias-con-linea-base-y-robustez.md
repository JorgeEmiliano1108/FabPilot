# C-05 hace detección de anomalías, con una línea base que debe superar y requisitos de robustez

Estado: aceptada (aprobada por el responsable el 2026-11-02)

**Principios.** TL-6 (Chollet §6.1, PDF 197; línea base, §5.2.2, PDF 176), TL-10 (Watt §5.3.1, PDF 128), TL-7 (Chollet §5.2, PDF 177) y TL-11 (medir antes de optimizar). Son método, no requisitos: si chocaran con la Matriz, gana la Matriz. Ninguno choca; la Matriz §1 ya incluye «Detección de anomalías con modelos clásicos de ML» y excluye el aprendizaje profundo.

**Contexto.** C-05 calcula el puntaje de riesgo de cada máquina cada 15 min y crea la alerta si supera el umbral (RF-06). Hoy el modelo es un placeholder que devuelve 0.0 (DT-19). Los únicos datos disponibles son los del simulador C-09: semilla fija, dos variables (`vibracion_mm_s`, `temperatura_c`) y una rampa lineal hasta `FALLA` que escribió el propio proyecto (`datos.md`). `CONTEXT.md` definía el **Puntaje de riesgo** como «probabilidad de falla», lo que un detector de anomalías no produce.

**Decisión.**
1. **Encuadre.** C-05 hace **detección de anomalías**, no clasificación. El puntaje (0 a 1) mide qué tan anómalo es el comportamiento reciente de la máquina frente a su operación normal; **no es una probabilidad calibrada** y la interfaz no lo muestra como porcentaje de probabilidad. `CONTEXT.md` se actualizó en este sentido.
2. **Línea base.** Un umbral fijo por variable: alerta cuando una variable pasa un valor fijo. La cifra es [Supuesto]: no tiene fuente y la fija el equipo al medir con el simulador (TL-11). El modelo solo reemplaza a la línea base si **alerta antes que ella** en las rampas del simulador hasta `FALLA` y **sin más falsas alarmas** en operación normal. Este ADR no propone cifras de anticipación ni de falsas alarmas: son [meta propuesta] por fijar al medir.
3. **Robustez (TL-10), como requisito de elegibilidad.** Cualquier modelo de C-05 debe usar estadísticos o costos robustos a lecturas atípicas y pasar una prueba con atípicos inyectados: un pico aislado **no** cruza el umbral y una rampa sostenida **sí**. La técnica concreta se decide al entrenar con datos; este ADR no la fija.
4. **Evaluación sin fugas (TL-7).** La partición entre entrenamiento y validación es por tiempo, sin duplicados. La función pura de partición y su prueba son la rebanada 07.

**Consecuencias.**
- El glosario cambia: el puntaje ya no «estima la probabilidad de falla». Si más adelante se quiere una probabilidad real, hay que pasar a clasificación con paros reales etiquetados; hoy no existen.
- Una anomalía no es una falla: un cambio legítimo de régimen de la máquina puede alertar sin que haya daño (falso positivo). El diagnóstico responde «sin evidencia suficiente» en ese caso.
- El puerto `ModeloDeRiesgo` ya tiene un contrato mínimo (`tests/contrato/test_modelo_de_riesgo.py`: número finito, 0.0 sin lecturas). Ese contrato se amplía con la prueba de atípicos cuando exista el modelo real (DT-19).
- No se afirma ningún desempeño fuera del simulador (ver el ADR 0015).

**Alternativas descartadas.**
- *Clasificación de falla.* Con datos solo del simulador, las etiquetas serían la rampa que el proyecto programó: el modelo aprendería el generador, no fallas (TL-8).
- *Media móvil por máquina como línea base.* La Matriz no la pide y es difícil de superar con datos sintéticos.
- *TL-10 «no aplica».* Dejaría sin cubrir el riesgo de que un pico de sensor dispare una alerta.
- *Fijar mediana/MAD y una persistencia de k lecturas.* Comprometería técnica y cifras [Supuesto] antes de ver datos.
