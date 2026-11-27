"""H-7 / T4: prueba de humo de que la red aprendió la rampa del simulador.

No es una prueba de calidad científica: verifica que el Puntaje de riesgo crece con
la degradación sintética en la partición de test (semillas no vistas en entrenamiento).
Si Spearman baja de 0.70 se activa T4-bis y se declara en el model card.
"""
from scipy.stats import spearmanr

from ms_prediccion.adaptadores.salida.modelo_red import ModeloRedNeuronal
from ms_prediccion.datos import generar
from ms_prediccion.dominio.modelos import LecturaResumen

UMBRAL = 0.70


def test_el_riesgo_correlaciona_con_la_rampa_en_semillas_no_vistas():
    modelo = ModeloRedNeuronal()
    ventanas, avances = generar.ventanas(generar.SEMILLAS_PRUEBA)
    puntajes = []
    for ventana in ventanas:
        lecturas = [
            LecturaResumen(id=f"L-{o.marca_de_tiempo.timestamp():.0f}", marca_de_tiempo=o.marca_de_tiempo, valores=o.valores)
            for o in ventana
        ]
        puntajes.append(modelo.puntuar(lecturas))

    correlacion = float(spearmanr(avances, puntajes).statistic)
    assert correlacion >= UMBRAL, f"Spearman {correlacion:.3f} < {UMBRAL}: promover T4-bis"


def test_el_artefacto_esta_versionado_y_su_declaracion_es_sintetica():
    import json
    from pathlib import Path

    meta = json.loads((Path(__file__).resolve().parents[2] / "modelos" / "riesgo-v1.meta.json").read_text(encoding="utf-8"))
    assert meta["version"] == "riesgo-v1"
    assert len(meta["sha256"]) == 64
    assert meta["metricas"]["spearman"] >= UMBRAL
    assert "no extrapolables" in meta["declaracion"]
