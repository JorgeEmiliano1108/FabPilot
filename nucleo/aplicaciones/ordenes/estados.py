"""Estados de un borrador de orden y sus transiciones (RF-09; D-25, D-27). Función pura: sin base de datos ni HTTP, así las reglas se prueban solas
y las vistas solo traducen. Un borrador pendiente se aprueba o se rechaza una sola vez; la decisión es final."""
from enum import StrEnum


class Estado(StrEnum):
    PENDIENTE = "pendiente"
    APROBADO = "aprobado"
    RECHAZADO = "rechazado"


class Decision(StrEnum):
    APROBAR = "aprobar"
    RECHAZAR = "rechazar"


RESULTADO_DE = {Decision.APROBAR: Estado.APROBADO, Decision.RECHAZAR: Estado.RECHAZADO}
RESULTADOS = tuple(RESULTADO_DE.values())          # los estados que puede tener una decisión: todos menos «pendiente»


class TransicionInvalida(Exception):
    """El borrador ya no está pendiente: no se puede decidir otra vez."""


def decidir(estado: Estado, decision: Decision) -> Estado:
    """Estado al que pasa un borrador cuando se toma `decision`. `ValueError` si la decisión no existe; `TransicionInvalida` si ya se decidió."""
    resultado = RESULTADO_DE[Decision(decision)]
    if estado != Estado.PENDIENTE:
        raise TransicionInvalida(f"El borrador ya está {estado.value}; la decisión es final.")
    return resultado
