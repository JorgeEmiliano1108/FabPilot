"""Valida el dataset de evaluación de respuestas (ADR 0054). No llama a NIM: eso es HITL."""
import json
import sys
from pathlib import Path

RUTA = Path(__file__).with_name("dataset.jsonl")
RESULTADOS = {"con_cita", "sin_evidencia", "negacion", "no_aprobado"}


def main() -> int:
    filas = [json.loads(linea) for linea in RUTA.read_text(encoding="utf-8").splitlines() if linea.strip()]
    fallos = []
    vistos = set()
    for fila in filas:
        if fila["resultado"] not in RESULTADOS:
            fallos.append(f"{fila['id']}: resultado desconocido")
        if fila["id"] in vistos:
            fallos.append(f"{fila['id']}: duplicado")
        vistos.add(fila["id"])
        cita = fila["cita_esperada"]
        if fila["resultado"] == "con_cita" and not (cita or "").startswith("M-"):
            fallos.append(f"{fila['id']}: una respuesta con cita debe citar Manual aprobado")
        if fila["resultado"] == "no_aprobado" and not (cita or "").startswith("I-"):
            fallos.append(f"{fila['id']}: el borrador debe citar I-")
        if fila["resultado"] in ("sin_evidencia", "negacion") and cita is not None:
            fallos.append(f"{fila['id']}: no debe haber cita")
    if fallos:
        print("evaluación: " + "; ".join(fallos))
        return 1
    print(f"evaluación: {len(filas)} casos válidos (ejecución con modelo real queda HITL)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
