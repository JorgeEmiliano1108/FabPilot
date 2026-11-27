"""Entrena la red neuronal del Puntaje de riesgo y escribe artefacto + model metadata.

Uso: `python -m ms_prediccion.datos.entrenar`. Sin red, sin GPU y con semilla fija:
el mismo dataset produce el mismo artefacto y las mismas métricas (reproducibilidad
declarada en el model card, no como RNF numerado).
"""
import hashlib
import json
import time
from pathlib import Path

from scipy.stats import spearmanr
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..adaptadores.salida.modelo_red import caracteristicas
from . import generar

VERSION = "riesgo-v1"
RUTA_MODELO = Path(__file__).resolve().parents[3] / "modelos" / f"{VERSION}.joblib"
RUTA_METADATOS = RUTA_MODELO.with_suffix(".meta.json")
UMBRAL_CORRELACION = 0.70
UMBRAL_RECALL = 0.80
UMBRAL_LATENCIA_MS = 100.0


def main() -> None:
    x_ent, y_ent = generar.ventanas(generar.SEMILLAS_ENTREGO)
    x_pru, y_pru = generar.ventanas(generar.SEMILLAS_PRUEBA)
    rasgos_entreno = [caracteristicas(v) for v in x_ent]
    modelo = make_pipeline(
        StandardScaler(),
        MLPRegressor(hidden_layer_sizes=(32, 16), activation="relu", max_iter=2000,
                     random_state=42, early_stopping=False),
    )
    modelo.fit(rasgos_entreno, y_ent)

    # Umbral de detección calibrado SOLO con entrenamiento: nunca se mira el test para elegirlo.
    predicciones_entreno = modelo.predict(rasgos_entreno)
    mejor = (0.0, 0.5)
    for candidato in (i / 100 for i in range(5, 96, 5)):
        tp = sum(1 for y, p in zip(y_ent, predicciones_entreno) if y > 0.10 and p > candidato)
        fp = sum(1 for y, p in zip(y_ent, predicciones_entreno) if y <= 0.10 and p > candidato)
        fn = sum(1 for y, p in zip(y_ent, predicciones_entreno) if y > 0.10 and p <= candidato)
        f1 = 2 * tp / max(1, 2 * tp + fp + fn)
        if f1 > mejor[0]:
            mejor = (f1, candidato)
    umbral_deteccion = mejor[1]

    rasgos_prueba = [caracteristicas(v) for v in x_pru]
    inicio = time.perf_counter()
    predicciones = modelo.predict(rasgos_prueba)
    latencia_ms = (time.perf_counter() - inicio) * 1000 / len(rasgos_prueba)

    correlacion = float(spearmanr(y_pru, predicciones).statistic)
    positivos = [i for i, y in enumerate(y_pru) if y > 0.10]
    recall = sum(1 for i in positivos if predicciones[i] > umbral_deteccion) / max(1, len(positivos))

    RUTA_MODELO.parent.mkdir(parents=True, exist_ok=True)
    import joblib
    joblib.dump(modelo, RUTA_MODELO)
    metadatos = {
        "version": VERSION,
        "sha256": hashlib.sha256(RUTA_MODELO.read_bytes()).hexdigest(),
        "arquitectura": "StandardScaler -> MLP(32, 16) ReLU",
        "umbral_deteccion": round(umbral_deteccion, 2),
        "lookback_lecturas": generar.LOOKBACK,
        "horizonte": 0,
        "particion": {"entreno": list(generar.SEMILLAS_ENTREGO), "prueba": list(generar.SEMILLAS_PRUEBA)},
        "metricas": {
            "spearman": round(correlacion, 4), "recall": round(recall, 4),
            "latencia_p95_ms_aprox": round(latencia_ms, 4),
            "umbrales": {"spearman": UMBRAL_CORRELACION, "recall": UMBRAL_RECALL, "latencia_ms": UMBRAL_LATENCIA_MS},
        },
        "promover": correlacion >= UMBRAL_CORRELACION and recall >= UMBRAL_RECALL and latencia_ms < UMBRAL_LATENCIA_MS,
        "declaracion": "Datos sintéticos del simulador; métricas no extrapolables a planta real.",
    }
    RUTA_METADATOS.write_text(json.dumps(metadatos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadatos, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
