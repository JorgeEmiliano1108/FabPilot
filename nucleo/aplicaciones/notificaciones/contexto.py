"""Contexto seguro de una Notificación, derivado de su referencia interna.

Nunca se expone `referencia_id`: solo IDs y la página, verificados por el servidor.
"""
from typing import Any


def contexto_de(referencia_id: str) -> dict[str, Any]:
    partes = (referencia_id or "").split(":")
    try:
        if partes[0] == "alerta" and len(partes) > 1:
            return {"tipo": "alerta", "alerta_id": int(partes[1])}
        if partes[0] == "mantenimiento" and len(partes) > 2:
            return {"tipo": "mantenimiento", "maquina_id": int(partes[1]), "pagina": int(partes[2])}
        # ADR 0062: el aviso de Modo Básico se referencia por Máquina y fecha, sin página de Manual.
        if partes[0] == "maquina" and len(partes) > 1:
            return {"tipo": "mantenimiento", "maquina_id": int(partes[1])}
    except (ValueError, IndexError):
        return {}
    return {}
