"""S11 · Re-ranking determinista de fragmentos recuperados (ADR 0054).

No cambia qué fragmentos son elegibles: todos vienen de un Manual aprobado.
Solo ordena por coincidencia con la pregunta, vigencia y deduplicación, para
que el modelo reciba primero lo más útil.
"""
import re
from typing import Any
from collections import Counter
from datetime import date

PALABRAS = re.compile(r"[a-záéíóúñ]{3,}")


def _fecha(valor: object) -> date | None:
    try:
        return date.fromisoformat(str(valor)[:10])
    except (ValueError, TypeError):
        return None


def rerankear(fragmentos: list[dict[str, Any]], consulta: str) -> list[dict[str, Any]]:
    terminos = [p for p in PALABRAS.findall(consulta.lower())]
    frase = " ".join(terminos)
    fechas = [f for f in (_fecha(x.get("fecha_verificacion")) for x in fragmentos) if f]
    referencia = max(fechas) if fechas else None
    hashes = Counter(str(x.get("hash_contenido") or "") for x in fragmentos if x.get("hash_contenido"))

    def puntos(fragmento: dict[str, Any]) -> float:
        texto = str(fragmento.get("texto") or "").lower()
        palabras = set(PALABRAS.findall(texto))
        valor = sum(1 for t in terminos if t in palabras) * 2.0
        if frase and frase in texto:
            valor += 3.0
        fecha = _fecha(fragmento.get("fecha_verificacion"))
        if fecha and referencia:
            valor += max(0.0, 1.0 - (referencia - fecha).days / 365.0)
        valor -= (hashes[str(fragmento.get("hash_contenido") or "")] - 1) * 1.5
        return valor

    return sorted(fragmentos, key=lambda f: (-puntos(f), int(f.get("fragmento_id") or 0)))
