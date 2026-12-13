"""DT-86: C-03 pide a C-06 la última Lectura por Máquina para decidir el Modo.

La prueba mira la frontera HTTP: captura la petición que sale (URL y token) y simula la respuesta.
No hay red ni PostgreSQL.
"""
import json
from datetime import datetime, timezone

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from aplicaciones.activos import cliente_telemetria

AHORA = datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc)


@pytest.fixture
def clave(monkeypatch):
    privada = Ed25519PrivateKey.generate()
    pem = privada.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                serialization.NoEncryption()).decode()
    monkeypatch.setenv("JWT_SA_01_PRIVADA", pem)
    monkeypatch.setenv("URL_TELEMETRIA", "http://telemetria:8000")
    return privada.public_key()


class Respuesta:
    def __init__(self, cuerpo):
        self._cuerpo = json.dumps(cuerpo).encode()

    def read(self):
        return self._cuerpo

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_pide_una_sola_vez_las_ultimas_lecturas_de_la_pyme_y_mapea_por_maquina(clave, monkeypatch):
    peticiones = []

    def urlopen(peticion, timeout, context):
        peticiones.append((peticion, timeout))
        return Respuesta([
            {"maquina_id": 7, "marca_de_tiempo": "2026-12-11T09:58:00Z"},
            {"maquina_id": 8, "marca_de_tiempo": "2026-12-11T08:30:00+00:00"},
        ])

    monkeypatch.setattr(cliente_telemetria.urllib.request, "urlopen", urlopen)
    assert cliente_telemetria.ultimas(1) == {
        7: datetime(2026, 12, 11, 9, 58, tzinfo=timezone.utc),
        8: datetime(2026, 12, 11, 8, 30, tzinfo=timezone.utc),
    }
    (peticion, _), = peticiones
    assert peticion.full_url == "http://telemetria:8000/v1/lecturas/ultimas?pyme_id=1"

    # Mínimo privilegio (ADR 0006 v2): SA-01, solo `lecturas:leer`, PYME en el token y vida corta.
    datos = jwt.decode(peticion.headers["Authorization"].split()[1], clave, algorithms=["EdDSA"],
                       audience="ms-telemetria")
    assert datos["sub"] == "SA-01" and datos["scope"] == "lecturas:leer" and datos["pyme"] == 1
    assert datos["iss"] and datos["jti"] and datos["exp"] - datos["iat"] <= 300


def test_sin_url_configurada_no_firma_ni_llama(clave, monkeypatch):
    monkeypatch.delenv("URL_TELEMETRIA")
    monkeypatch.setattr(cliente_telemetria.urllib.request, "urlopen",
                        lambda *a, **k: pytest.fail("no debe llamar sin URL"))
    assert cliente_telemetria.ultimas(1) == {}


def test_si_c06_no_responde_el_panel_no_se_cae(clave, monkeypatch):
    """La ausencia de C-06 no se convierte en un error del panel: modo_de conserva su respaldo."""
    def sin_red(*a, **k):
        raise OSError("sin red")

    monkeypatch.setattr(cliente_telemetria.urllib.request, "urlopen", sin_red)
    assert cliente_telemetria.ultimas(1) == {}


def test_calidad_pide_el_resumen_de_la_pyme_y_mapea_por_maquina(clave, monkeypatch):
    """ND-03: aceptadas, rechazadas y motivos por Máquina; el cero no se confunde con «no se pudo»."""
    peticiones = []

    def urlopen(peticion, timeout, context):
        peticiones.append(peticion)
        return Respuesta([
            {"maquina_id": 7, "aceptadas": 96, "rechazadas": 4,
             "motivos": [{"motivo": "fuera de esquema: valores", "conteo": 4}]},
        ])

    monkeypatch.setattr(cliente_telemetria.urllib.request, "urlopen", urlopen)
    desde, hasta = datetime(2026, 12, 11, 0, 0, tzinfo=timezone.utc), datetime(2026, 12, 12, 0, 0, tzinfo=timezone.utc)
    assert cliente_telemetria.calidad(1, desde=desde, hasta=hasta) == {
        7: {"aceptadas": 96, "rechazadas": 4, "motivos": [{"motivo": "fuera de esquema: valores", "conteo": 4}]},
    }
    url = peticiones[0].full_url
    assert "/v1/rechazos/resumen?" in url and "pyme_id=1" in url and "desde=2026-12-11" in url


def test_sin_respuesta_de_c06_la_calidad_es_vacia_no_cero(clave, monkeypatch):
    def sin_red(*a, **k):
        raise OSError("sin red")

    monkeypatch.setattr(cliente_telemetria.urllib.request, "urlopen", sin_red)
    assert cliente_telemetria.calidad(1) == {}
