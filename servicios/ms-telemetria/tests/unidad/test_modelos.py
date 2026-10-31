"""RF-04: validación de lecturas. Cada regla del esquema se rechaza en el dominio."""
from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from ms_telemetria.dominio.modelos import LecturaEntrante

AHORA = lambda: datetime.now(timezone.utc)
BUENA = lambda: {"dispositivo_id": "sim-01", "marca_de_tiempo": AHORA(), "valores": {"vibracion_mm_s": 7.8, "temperatura_c": 68.0}}


def test_acepta_una_lectura_valida():
    assert LecturaEntrante(**BUENA()).valores["temperatura_c"] == 68.0


@pytest.mark.parametrize("cambio", [
    {"marca_de_tiempo": datetime(2026, 10, 25, 14, 0)},                       # sin zona horaria
    {"marca_de_tiempo": AHORA() + timedelta(hours=1)},                        # en el futuro
    {"valores": {}},                                                           # vacío
    {"valores": {"x": float("nan")}},                                          # no finito
    {"valores": {"Vibracion": 1.0}},                                           # nombre inválido
    {"valores": {f"v{i}": 1.0 for i in range(33)}},                            # demasiados
    {"dispositivo_id": "con espacios"},                                        # id inválido
    {"dispositivo_id": "x" * 65},
])
def test_rechaza_lecturas_fuera_de_esquema(cambio):
    with pytest.raises(ValidationError):
        LecturaEntrante(**{**BUENA(), **cambio})


def test_rechaza_campos_extra():
    """Un cuerpo no puede traer pyme_id ni maquina_id: salen del dispositivo registrado."""
    with pytest.raises(ValidationError):
        LecturaEntrante(**{**BUENA(), "pyme_id": 99})
