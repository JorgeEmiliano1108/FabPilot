"""D-07 (ADR 0006): tokens de servicio con alcance. SA-03 crea alertas; SA-02 no."""
import time

import jwt
import pytest
from django.conf import settings
from rest_framework.test import APIClient

URL = "/api/interno/v1/alertas/"


def token(sub, scope, clave, exp=300):
    return jwt.encode({"sub": sub, "scope": scope, "pyme": 1, "exp": int(time.time()) + exp}, clave, algorithm="HS256")


def llamar(tk=None):
    c = APIClient()
    if tk:
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {tk}")
    return c.post(URL, {}, format="json")


def test_sin_token_es_401(db):
    assert llamar().status_code == 401


def test_firma_con_clave_equivocada_es_401(db):
    assert llamar(token("SA-03", "alertas:crear", "otra-clave")).status_code == 401


def test_token_vencido_es_401(db):
    assert llamar(token("SA-03", "alertas:crear", settings.CLAVES_SERVICIO["SA-03"], exp=-10)).status_code == 401


def test_cuenta_desconocida_es_401(db):
    assert llamar(token("SA-99", "alertas:crear", "x")).status_code == 401


def test_sa02_no_puede_crear_alertas(db):
    assert llamar(token("SA-02", "alertas:crear", settings.CLAVES_SERVICIO["SA-02"])).status_code == 403


def test_sa03_sin_el_alcance_es_403(db):
    assert llamar(token("SA-03", "otra:cosa", settings.CLAVES_SERVICIO["SA-03"])).status_code == 403


def test_un_token_de_usuario_no_sirve_en_la_api_interna(crear_usuario, cliente_de, pyme_a):
    from nucleo_comun.roles import Rol
    r = cliente_de(crear_usuario(Rol.ADMIN, pyme_a)).post(URL, {}, format="json")
    assert r.status_code == 401
