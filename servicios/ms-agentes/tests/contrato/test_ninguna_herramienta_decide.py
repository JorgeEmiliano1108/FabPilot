"""P-S06 (parcial), LLM06: ningún puerto de salida tiene una operación con poder de decisión (aprobar, enviar, pagar, borrar, editar).

P-S06 queda parcial: falta el límite de monto, que llega con el endpoint de T-05 (DT-17).

Amplía a TODOS los puertos la inspección de tests/unidad/test_limites_y_herramientas.py, que solo mira dos. El comportamiento
(todo borrador nace «borrador») lo cubre test_t05_creador_de_borradores.py.
"""
import inspect
import typing

from ms_agentes.puertos import salida

PROHIBIDAS = ("aprob", "enviar", "pagar", "borrar", "elimin", "editar", "rechaz", "confirm")
HERRAMIENTAS = {"LectorDeLecturas", "ConsultorDeRiesgo", "LectorDeHistorialParos", "BuscadorDeRepuestos", "CreadorDeBorradores"}


def puertos_de_salida() -> list[type]:
    return [v for v in vars(salida).values()
            if inspect.isclass(v) and getattr(v, "_is_protocol", False) and v is not typing.Protocol and v.__module__ == salida.__name__]


def miembros_peligrosos(clases) -> list[str]:
    return sorted(f"{c.__name__}.{n}" for c in clases for n in dir(c) if not n.startswith("_") and any(p in n.lower() for p in PROHIBIDAS))


def test_ningun_puerto_de_salida_puede_decidir():
    puertos = puertos_de_salida()
    assert HERRAMIENTAS <= {c.__name__ for c in puertos}  # la inspección sí ve T-01 a T-05
    assert miembros_peligrosos(puertos) == []


def test_la_inspeccion_detecta_un_puerto_peligroso():
    class Maligno(typing.Protocol):
        def aprobar_orden(self, orden_id: str) -> None: ...

    assert miembros_peligrosos([Maligno]) == ["Maligno.aprobar_orden"]
