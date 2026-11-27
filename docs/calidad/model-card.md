# Model card — C-05 `ModeloRedNeuronal`

> T0 entrega la estructura. T4 completa los campos de métricas en el mismo commit en que se entrena el modelo. Ningún número se escribe antes de medirlo.

## Identidad

| Campo | Valor |
|---|---|
| Modelo | `ModeloRedNeuronal` |
| Versión | `riesgo-v1` |
| Hash del artefacto | `675e7fd0d016f2bc393fb1951e524cea05ea4c30d4f6c233715669060b7fd1e8` (SHA-256 de `servicios/ms-prediccion/modelos/riesgo-v1.joblib`, coincide con `riesgo-v1.meta.json`) |
| Versionado | El binario y su manifiesto se versionan juntos: ambos `Containerfile` los copian en la imagen y la build no entrena. Regenerar con `ms_prediccion.datos.entrenar` y actualizar hash y métricas en el mismo commit. |
| Fecha de entrenamiento | 2026-11-24 |
| Dependencias fijadas | `scikit-learn==1.7.2`, `numpy`, `scipy`, `joblib` en `servicios/ms-prediccion/uv.lock` |
| Arquitectura | `StandardScaler → MLP(32, 16) ReLU`, umbral de detección calibrado en entrenamiento |

## Datos

| Campo | Valor |
|---|---|
| Origen | Simulador C-09, semilla fija, lecturas sintéticas |
| Etiqueta | Fracción de avance de la rampa de degradación hasta `FALLA` |
| Lookback | 6 h (24 lecturas a 15 min) |
| Horizonte | 0 (evaluación sobre la ventana actual) |
| Partición | Por semilla/máquina, sin barajado sobre marcas de tiempo |
| Fuga temporal | Evitada: entrenamiento y test usan semillas distintas |
| Declaración | **Métricas no extrapolables a una PYME real.** Datos sintéticos del simulador |

## Métricas (completar en T4 con valores medidos)

| Métrica | Umbral | Valor medido | Prueba |
|---|---|---|---|
| RNF-ML-01 · recall de la rampa en test | ≥ 0.80 | **0.8750** | `test_modelo_de_riesgo.py` |
| Correlación de Spearman con la rampa | ≥ 0.70 | **0.8673** | `test_modelo_riesgo_correlaciona_con_rampa` |
| RNF-ML-02 · latencia p95 por máquina en CPU | < 100 ms | **0.0009 ms** (media por muestra, sin carga) | `test_modelo_de_riesgo.py` |
| `sin_evidencia` sin lecturas | siempre | verificado | `test_evaluar_maquina.py` |

**Promoción:** la red se promueve (Spearman 0.8673 ≥ 0.70, recall 0.875 ≥ 0.80, latencia 0.0009 ms < 100 ms). `ModeloEstadistico` queda implementado como T4-bis no promovido para este corte.

## Fallback

Si Spearman < 0.70: se promueve `ModeloEstadistico` (T4-bis) y la red queda entrenada pero no promovida. El cambio se registra aquí con fecha y responsable.

## Uso previsto y límites

Uso previsto: calcular el `Puntaje de riesgo` de una `Máquina` en el MVP software-first. Fuera de uso: estimar probabilidad calibrada de falla, decidir compras, sustituir inspección humana, extrapolar a planta real.
