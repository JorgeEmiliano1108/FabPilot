"""WP-04 / ADR 0014: el temporizador llama a un endpoint único; la clave compartida evita
que un servicio cualquiera de la red interna dispare un lote por accidente."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ms_prediccion.adaptadores.entrada.api import crear_router
from ms_prediccion.dominio.modelos import ResultadoDeRiesgo

CLAVE = "clave-de-prueba-del-temporizador"
RESULTADO = ResultadoDeRiesgo(
    id="R-1-7-20261205T120000Z", pyme_id=1, maquina_id=7, puntaje=0.9, umbral=0.7,
    nivel="alto", alerta_creada_id=11, diagnostico_id="traza-11",
)


class DisparadorFalso:
    def __init__(self):
        self.llamadas = 0

    def __call__(self):
        self.llamadas += 1
        return [RESULTADO]


def _app(disparador, clave):
    def verificar():
        return None

    app = FastAPI()
    app.include_router(crear_router(lambda p, m: None, verificar, disparador, clave))
    return app


def test_el_temporizador_dispara_y_recibe_el_resultado():
    disparador = DisparadorFalso()
    cliente = TestClient(_app(disparador, CLAVE))

    r = cliente.post("/v1/lote", headers={"X-Lote-Clave": CLAVE})

    assert r.status_code == 200, r.content
    assert disparador.llamadas == 1
    assert r.json()["evaluaciones"][0]["id"] == RESULTADO.id


def test_una_clave_erronea_no_dispara():
    disparador = DisparadorFalso()
    cliente = TestClient(_app(disparador, CLAVE))

    r = cliente.post("/v1/lote", headers={"X-Lote-Clave": "otra"})

    assert r.status_code == 401
    assert disparador.llamadas == 0


def test_sin_clave_configurada_falla_cerrado():
    disparador = DisparadorFalso()
    cliente = TestClient(_app(disparador, None))

    r = cliente.post("/v1/lote", headers={"X-Lote-Clave": CLAVE})

    assert r.status_code == 503
    assert disparador.llamadas == 0
