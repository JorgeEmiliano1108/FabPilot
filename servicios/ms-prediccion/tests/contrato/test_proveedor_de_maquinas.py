"""Contrato de ProveedorDeMaquinas (ADR 0014): el único camino de C-05 a las máquinas y umbrales."""
import httpx

from ms_prediccion.dominio.errores import ServicioExternoRechazo
import jwt

from ms_prediccion.adaptadores.salida.clientes_http import ClienteMaquinasNucleo
from ms_prediccion.dominio.modelos import MaquinaAEvaluar
from tests.claves import PARES


def test_lista_maquinas_con_su_umbral_y_alcance_de_plataforma():
    vistos = []

    def falso(req: httpx.Request) -> httpx.Response:
        datos = jwt.decode(req.headers["authorization"].split()[1], PARES["SA-03"].public_key(), algorithms=["EdDSA"], options={"verify_aud": False})
        vistos.append((req.url.path, datos["sub"], datos["scope"], datos["pyme"]))
        return httpx.Response(200, json={"maquinas": [
            {"pyme_id": 1, "maquina_id": 7, "umbral": 0.7},
            {"pyme_id": 2, "maquina_id": 9, "umbral": 0.6},
        ]})

    cliente = ClienteMaquinasNucleo("http://falso", PARES["SA-03"],
                                    httpx.Client(base_url="http://falso", transport=httpx.MockTransport(falso)))

    assert cliente.listar() == [MaquinaAEvaluar(pyme_id=1, maquina_id=7, umbral=0.7),
                                MaquinaAEvaluar(pyme_id=2, maquina_id=9, umbral=0.6)]
    assert vistos == [("/api/interno/v1/maquinas/", "SA-03", "maquinas:leer:todas", 0)]


def test_un_fallo_de_red_no_se_traga_la_excepcion():
    def falso(_req):
        return httpx.Response(500)

    cliente = ClienteMaquinasNucleo("http://falso", PARES["SA-03"],
                                    httpx.Client(base_url="http://falso", transport=httpx.MockTransport(falso)))
    try:
        cliente.listar()
    except ServicioExternoRechazo as e:
        assert e.estado == 500
        return
    raise AssertionError("un 500 de C-03 debe fallar cerrado, no devolver una lista vacía")
