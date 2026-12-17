"""D-07 (ADR 0006): tokens de servicio con alcance. SA-03 crea alertas; SA-02 no."""
import time

import jwt
import pytest
from rest_framework.test import APIClient

from tests.claves import PARES, token as firmar

URL = "/api/interno/v1/alertas/"


def token(sub, scope, clave=None, exp=300, **extra):
    return firmar(sub, scope=scope, clave=clave, exp=int(time.time()) + exp, **extra)


def llamar(tk=None):
    c = APIClient()
    if tk:
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {tk}")
    return c.post(URL, {}, format="json")


def test_sin_token_es_401(db):
    assert llamar().status_code == 401


def test_firma_con_clave_equivocada_es_401(db):
    assert llamar(token("SA-03", "alertas:crear", PARES["SA-02"])).status_code == 401


def test_token_vencido_es_401(db):
    assert llamar(token("SA-03", "alertas:crear", exp=-10)).status_code == 401


def test_cuenta_desconocida_es_401(db):
    assert llamar(token("SA-04", "alertas:crear")).status_code == 401


def test_sa02_no_puede_crear_alertas(db):
    assert llamar(token("SA-02", "alertas:crear")).status_code == 403


def test_sa03_sin_el_alcance_es_403(db):
    assert llamar(token("SA-03", "otra:cosa")).status_code == 403


def token_con_kid_no_textual():
    """DT-97: PyJWT no deja emitirlo, así que el JWS se arma a mano con `kid` como lista."""
    import base64
    import json

    def b64(datos):
        return base64.urlsafe_b64encode(datos).rstrip(b"=").decode()

    ahora = int(time.time())
    cabecera = b64(json.dumps({"alg": "EdDSA", "kid": ["SA-03"]}).encode())
    cuerpo = b64(json.dumps({"sub": "SA-03", "scope": "alertas:crear", "pyme": 1, "iat": ahora,
                             "exp": ahora + 300, "aud": "nucleo", "iss": "fabpilot", "jti": "x"}).encode())
    firma = b64(PARES["SA-03"].sign(f"{cabecera}.{cuerpo}".encode()))
    return f"{cabecera}.{cuerpo}.{firma}"


# ADR 0006 v2 / A-1: solo EdDSA, con la pública que indica `kid` y con `sub` igual a `kid`.
RECHAZADOS = {
    "sub distinto de kid": lambda: firmar("SA-03", sub="SA-02"),
    "sin kid": lambda: firmar("SA-03", kid=False),
    "HS256": lambda: firmar("SA-03", clave="secreto-cualquiera-de-32-bytes!!", alg="HS256"),
    "alg none": lambda: jwt.encode({"sub": "SA-03", "scope": "alertas:crear", "pyme": 1, "exp": int(time.time()) + 300},
                                   None, algorithm="none", headers={"kid": "SA-03"}),
    "kid no textual": token_con_kid_no_textual,
    "emisor desconocido": lambda: firmar("SA-03", iss="atacante"),
    "pyme texto": lambda: firmar("SA-03", pyme="1"),
    "pyme booleana": lambda: firmar("SA-03", pyme=True),
    "sin scope": lambda: firmar("SA-03", sin=("scope",)),
    "basura": lambda: "no-es-un-jwt",
}


@pytest.mark.parametrize("caso", RECHAZADOS)
def test_token_de_servicio_mal_formado_o_falsificado_es_401(db, caso):
    assert llamar(RECHAZADOS[caso]()).status_code == 401


def test_un_token_de_usuario_no_sirve_en_la_api_interna(crear_usuario, cliente_de, pyme_a):
    from nucleo_comun.roles import Rol
    r = cliente_de(crear_usuario(Rol.ADMIN, pyme_a)).post(URL, {}, format="json")
    assert r.status_code == 401
