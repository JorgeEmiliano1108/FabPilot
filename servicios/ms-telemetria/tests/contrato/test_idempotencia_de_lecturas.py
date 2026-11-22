"""DT-68: idempotencia de lecturas por UUID generado en el dispositivo (patrón RF-13). Reenviar no duplica."""
import pytest
from datetime import datetime, timezone
from pydantic import ValidationError
from uuid import uuid4

from ms_telemetria.dominio.modelos import Dispositivo, LecturaEntrante, LecturaEntranteDeRed


def _entrante(uuid_cliente):
    return LecturaEntrante(dispositivo_id="sim-01", marca_de_tiempo=datetime.now(timezone.utc),
                           valores={"v": 1.0}, uuid_cliente=uuid_cliente)


def test_reenviar_la_misma_lectura_devuelve_el_mismo_id(fabrica):
    disp = Dispositivo(id="sim-01", pyme_id=1, maquina_id=7)
    repos = fabrica.lecturas(disp)
    uid = uuid4()
    assert repos.guardar(disp, _entrante(uid)).id == repos.guardar(disp, _entrante(uid)).id


def test_dos_uuid_distintos_son_dos_lecturas(fabrica):
    disp = Dispositivo(id="sim-01", pyme_id=1, maquina_id=7)
    repos = fabrica.lecturas(disp)
    a = repos.guardar(disp, _entrante(uuid4()))
    b = repos.guardar(disp, _entrante(uuid4()))
    assert a.id != b.id


def test_el_uuid_de_dispositivo_es_obligatorio():
    with pytest.raises(ValidationError):
        LecturaEntranteDeRed(dispositivo_id="sim-01", marca_de_tiempo=datetime.now(timezone.utc), valores={"v": 1.0})
