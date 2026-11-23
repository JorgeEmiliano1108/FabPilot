"""S9: única construcción del contexto que ve el modelo (LLM02, LLM09).

Antes había dos copias de `datos_para_el_modelo`. Aquí se concentra la regla: solo IDs y datos técnicos,
causa recortada, PII enmascarada y, si existe, el perfil de la Máquina con su longevidad ya calculada.
El número de serie no se envía al modelo.
"""
from datetime import datetime, timezone

from .maquina import PerfilDeMaquina, calcular_longevidad
from .privacidad import enmascarar

MAX_CAUSA = 200


def construir_contexto_del_modelo(estado: dict, perfil: PerfilDeMaquina | None = None, ahora: datetime | None = None) -> dict:
    datos = {
        "lecturas": [{"id": x.id, "valores": x.valores} for x in estado.get("lecturas", [])],
        "paros": [{"id": p.id, "tipo": p.tipo, "causa": p.causa[:MAX_CAUSA]} for p in estado.get("paros", [])],
        "riesgo": estado["riesgo"].model_dump() if estado.get("riesgo") else None,
    }
    if perfil is not None:
        longevidad = calcular_longevidad(perfil, estado.get("paros", []), ahora or datetime.now(timezone.utc))
        datos["maquina"] = {
            "id": perfil.id, "nombre": perfil.nombre, "tipo": perfil.tipo,
            "fabricante": perfil.fabricante, "modelo": perfil.modelo,
            "longevidad": longevidad.model_dump(mode="json"),
        }
    return enmascarar(datos)
