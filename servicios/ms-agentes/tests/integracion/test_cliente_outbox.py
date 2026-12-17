"""El cliente del outbox firma con el alcance explícito de plataforma (DT-104)."""
import json

import httpx
import jwt

from ms_agentes.adaptadores.salida.clientes_http import ClienteOutbox
from tests.claves import PARES


def cliente_con_captura(vistos):
    def responder(peticion):
        vistos.append(peticion)
        return httpx.Response(200, json={"pendiente": False})

    http = httpx.Client(base_url="https://django:8443", transport=httpx.MockTransport(responder))
    return ClienteOutbox("https://django:8443", PARES["SA-02"], http)


def test_reclamar_firma_con_alcance_de_plataforma_y_pyme_cero():
    vistos = []
    assert cliente_con_captura(vistos).reclamar() is None
    datos = jwt.decode(vistos[0].headers["authorization"].split()[1], PARES["SA-02"].public_key(),
                       algorithms=["EdDSA"], options={"verify_aud": False})
    assert datos["alcance"] == "plataforma" and datos["pyme"] == 0


def test_liberar_firma_con_alcance_de_plataforma_y_el_lease():
    vistos = []
    cliente_con_captura(vistos).liberar(7, "lease-1")
    datos = jwt.decode(vistos[0].headers["authorization"].split()[1], PARES["SA-02"].public_key(),
                       algorithms=["EdDSA"], options={"verify_aud": False})
    assert datos["alcance"] == "plataforma" and datos["pyme"] == 0
    assert json.loads(vistos[0].read()) == {"diagnostico_id": 7, "lease": "lease-1"}
