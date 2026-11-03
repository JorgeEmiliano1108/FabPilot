# Los datos del simulador no son datos de planta: riesgos registrados y auditoría de predicciones

Estado: aceptada (aprobada por el responsable el 2026-11-02)

**Principios.** TL-8 (Chollet §6.1, PDF 200 y 201; auditoría de una muestra, §6.3.3, PDF 212), TL-5 (Rapaport §17.5 y §17.6.2, PDF 925 y 930; procedencia) y TL-3 (adición sin modificar).

**Contexto.** Todo dato de entrenamiento y de prueba viene del simulador C-09, que genera lecturas con semilla fija y una rampa lineal hasta `FALLA`. Eso no representa una planta real. C-05 no tiene base de datos (Matriz §6.4 solo prevé C-07 y C-08) y solo las alertas llevarían procedencia (TL-5): una falla que el modelo no detecta no dejaría ningún rastro.

**Decisión.**
1. **Puerto `RegistroDePredicciones`** en C-05 (por crear), con un adaptador que escribe cada puntaje calculado, **también los que no generan alerta**, como registro estructurado en logs, igual que las trazas. Campos mínimos: PYME, máquina, puntaje, umbral, versión del modelo, huella del conjunto de datos de entrenamiento, IDs de las lecturas usadas y momento del cálculo. Los nombres finales de campo los fija el ADR de formatos y metadatos (rebanada 09), no este. No añade tablas ni cambia la Matriz §6.
2. **Huella del conjunto de entrenamiento.** Mientras el conjunto sea sintético, es el SHA-256 de la versión del generador del simulador más su semilla y parámetros. Cuando existan datos reales, es el SHA-256 del archivo exportado. Ese cambio de criterio es un punto de revisión.
3. **Registro de riesgos** (abajo). Ningún resultado medido con el simulador se presenta como desempeño en planta.

| ID | Riesgo | Efecto | Mitigación | Estado |
|---|---|---|---|---|
| RD-1 | **Datos no representativos (TL-8):** el simulador genera rampas lineales y dos variables; una planta tiene regímenes, ruido y fallas que no están en esos datos | Falsos negativos y positivos que no se ven al medir con datos sintéticos | Marcar todo resultado como sintético; no afirmar precisión fuera del simulador; reevaluar con datos reales antes de cualquier piloto | Abierto |
| RD-2 | Deriva: cambia el régimen de la máquina o el sensor se desgasta | El modelo envejece sin avisar | Auditar a mano una muestra de las predicciones registradas (TL-8). La frecuencia y el tamaño de la muestra son [Supuesto] por fijar | Abierto |
| RD-3 | Falsos negativos invisibles si solo se guardan las alertas | Una falla sin alerta no deja rastro | Registrar todas las predicciones (decisión 1) | Mitigado al implementar el puerto |
| RD-4 | El adaptador de log depende del logging estructurado, que no existe (DT-07) | Sin él, la auditoría por logs no es posible | Cerrar DT-07 antes de contar el registro como evidencia | Abierto |
| RD-5 | Una anomalía no es una falla (ADR 0013): un cambio de régimen legítimo alerta | Falsas alarmas y desgaste de confianza | Línea base que el modelo debe superar sin más falsas alarmas; diagnóstico «sin evidencia suficiente» | Abierto |

El tráfico interno sin TLS ya está registrado como DT-08 y R-1 (`seguridad-por-diseno.md` §3); no se repite aquí.

**Consecuencias.**
- La auditoría de falsos negativos queda posible sin tocar el esquema de C-07, pero depende de DT-07 (RD-4).
- Cambiar el adaptador de log por uno persistente (una tabla en C-07 vía C-03) es agregar un módulo y una entrada de configuración, sin tocar el dominio (TL-3). Exigiría su propio ADR por el alcance nuevo de SA-03.
- Falta el puerto en `puertos/salida.py` de C-05 y su suite de contrato; se hace después de aprobar este ADR, igual que los demás contratos de puerto (rebanada 05).

**Alternativas descartadas.**
- *Tabla en C-07 vía C-03.* Consultable y duradera, pero cambia la Matriz §6 (permisos), añade tabla y endpoint y pide su propio ADR.
- *Procedencia solo en las alertas.* No permite encontrar falsos negativos.
- *Herramienta de versionado de datos.* Ninguna está en las fuentes: sería una tecnología nueva decidida sin respaldo.
- *Hash siempre del archivo, incluso sintético.* Obliga a materializar y guardar archivos que se pueden regenerar, y hay que decidir dónde viven (no en el repositorio).
