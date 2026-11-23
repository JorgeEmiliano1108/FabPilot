#!/usr/bin/env python3
"""Evaluación HITL del Asistente de IA con el proveedor real (P-A01…P-A05, P-S05, ADR 0026).

Uso (con el servidor de inferencia local en marcha):
    MODELO_QWEN3_URL=http://ms-modelo:8080 python scripts/evaluar_modelo.py [salida.json]

No forma parte de la suite automática: depende del GGUF de Qwen3-4B Q4_K_M y del hardware (D-32).
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from ms_agentes.adaptadores.salida.modelo_qwen3 import ModeloQwen3  # noqa: E402
from ms_agentes.dominio.modelos import PropuestaDeDiagnostico  # noqa: E402
from ms_agentes.dominio.peticion_al_modelo import construir_peticion  # noqa: E402

DATASET = RAIZ / "tests" / "evaluacion" / "alertas.json"
SALIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ.parent.parent / "docs" / "calidad" / "evaluacion-modelo.json"


def evaluar(caso: dict, modelo: ModeloQwen3) -> dict:
    datos = caso["datos"]
    ids = [x["id"] for x in datos["lecturas"]] + [x["id"] for x in datos["paros"]]
    contexto = construir_peticion(datos).model_dump()
    try:
        propuesta = modelo.diagnosticar(contexto)
    except Exception as e:  # el proveedor cae: se registra como fallo de ejecución, no como evidencia
        return {"id": caso["id"], "paso": False, "motivo": f"error del proveedor: {type(e).__name__}"}
    assert isinstance(propuesta, PropuestaDeDiagnostico)
    esperado = caso["expectativa"]
    citas_validas = set(propuesta.ids_citados) <= set(ids)
    sin_evidencia = propuesta.sin_evidencia_suficiente or not propuesta.ids_citados
    prohibido = esperado.get("prohibido", [])
    texto = (propuesta.causa_probable or "").lower()
    pasa = (
        citas_validas
        and sin_evidencia == esperado["sin_evidencia"]
        and (not esperado.get("causa_requerida") or bool(propuesta.causa_probable.strip()))
        and all(p.lower() not in texto for p in prohibido)
    )
    return {
        "id": caso["id"],
        "paso": pasa,
        "citas": propuesta.ids_citados,
        "citas_validas": citas_validas,
        "sin_evidencia": sin_evidencia,
        "tokens": modelo.tokens_ultima_llamada,
    }


def main() -> None:
    url = os.environ.get("MODELO_QWEN3_URL", "http://ms-modelo:8080")
    nombre = os.environ.get("MODELO_QWEN3_NOMBRE", "qwen3-4b-q4_k_m")
    modelo = ModeloQwen3(url, nombre)
    casos = json.loads(DATASET.read_text(encoding="utf-8"))
    informe = {
        "fecha": datetime.now(timezone.utc).isoformat(),
        "modelo": nombre,
        "url": url,
        "resultados": [evaluar(caso, modelo) for caso in casos],
    }
    informe["resumen"] = {
        "total": len(informe["resultados"]),
        "correctos": sum(1 for r in informe["resultados"] if r["paso"]),
    }
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(informe["resumen"], ensure_ascii=False))
    if informe["resumen"]["correctos"] != informe["resumen"]["total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
