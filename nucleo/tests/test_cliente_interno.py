"""La petición firmada de C-03 a un servicio interno se arma en un solo sitio; la política ante fallos la pone cada adaptador."""
import pytest

from nucleo_comun import cliente_interno


class Respuesta:
    def __init__(self, contenido: bytes):
        self.contenido = contenido

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.contenido


@pytest.fixture()
def enviado(monkeypatch):
    visto: dict = {"respuesta": b'{"ok": true}'}

    def urlopen(peticion, timeout, context):
        visto.update(peticion=peticion, espera=timeout, tls=context)
        return Respuesta(visto["respuesta"])

    monkeypatch.setattr(cliente_interno.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(cliente_interno, "contexto_tls_interno", lambda: "tls")
    monkeypatch.setattr(cliente_interno, "emitir_token_de_servicio", lambda *a: "|".join(map(str, a)))
    return visto


def pedir(**extra):
    return cliente_interno.pedir("https://servicio:8000/", "/v1/x", cuenta="SA-02", alcance="a:leer", pyme_id=7,
                                 audiencia="ms-x", espera=3.0, **extra)


def test_firma_con_la_cuenta_el_alcance_la_pyme_y_la_audiencia(enviado):
    assert pedir() == {"ok": True}
    peticion = enviado["peticion"]
    assert peticion.full_url == "https://servicio:8000/v1/x" and peticion.get_method() == "GET"
    assert peticion.headers["Authorization"] == "Bearer SA-02|a:leer|7|ms-x"
    assert (enviado["espera"], enviado["tls"], peticion.data) == (3.0, "tls", None)


def test_un_cuerpo_viaja_como_json_por_post(enviado):
    pedir(cuerpo={"n": 1})
    peticion = enviado["peticion"]
    assert peticion.get_method() == "POST" and peticion.data == b'{"n": 1}'
    assert peticion.headers["Content-type"] == "application/json"


def test_una_respuesta_vacia_es_none(enviado):
    enviado["respuesta"] = b""
    assert pedir() is None
