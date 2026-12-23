"""DT-42 (SI-06): aislar una PYME durante un incidente corta a sus personas y servicios, y solo a ella."""
import io
import time

import pytest
from django.core.management import CommandError, call_command
from rest_framework.test import APIClient

from nucleo_comun.roles import Rol
from tests.claves import token as firmar
from tests.conftest import CLAVE

YO, ACCESO, REFRESCO = "/api/v1/auth/yo/", "/api/v1/auth/token/", "/api/v1/auth/refresh/"


def aislar(pyme, *opciones):
    salida = io.StringIO()
    call_command("aislar_pyme", str(pyme.pk), *opciones, stdout=salida)
    return salida.getvalue()


def entrar(usuario):
    return APIClient().post(ACCESO, {"email": usuario.email, "password": CLAVE}, format="json")


def con_acceso(tokens):
    cliente = APIClient()
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    return cliente


@pytest.fixture
def dos_sesiones(crear_usuario, pyme_a, pyme_b):
    a, b = crear_usuario(Rol.TECNICO, pyme_a, "a@prueba.mx"), crear_usuario(Rol.TECNICO, pyme_b, "b@prueba.mx")
    return (a, entrar(a).json()), (b, entrar(b).json())


def test_una_pyme_aislada_no_entra_ni_usa_los_tokens_que_ya_tenia(dos_sesiones, pyme_a):
    (a, tokens_a), (b, tokens_b) = dos_sesiones
    aislar(pyme_a)

    assert con_acceso(tokens_a).get(YO).status_code == 401
    assert APIClient().post(REFRESCO, {"refresh": tokens_a["refresh"]}, format="json").status_code == 401
    assert entrar(a).status_code == 401

    assert con_acceso(tokens_b).get(YO).status_code == 200
    assert APIClient().post(REFRESCO, {"refresh": tokens_b["refresh"]}, format="json").status_code == 200
    assert entrar(b).status_code == 200


def test_al_levantar_se_entra_de_nuevo_pero_las_sesiones_anteriores_no_reviven(dos_sesiones, pyme_a):
    (a, tokens_a), _ = dos_sesiones
    aislar(pyme_a)
    aislar(pyme_a, "--levantar")

    assert APIClient().post(REFRESCO, {"refresh": tokens_a["refresh"]}, format="json").status_code == 401
    assert entrar(a).status_code == 200


def test_el_admin_tampoco_admite_a_una_pyme_aislada(crear_usuario, pyme_a, rf):
    from django.contrib.auth import authenticate

    usuario = crear_usuario(Rol.TECNICO, pyme_a)
    aislar(pyme_a)
    assert authenticate(rf.post("/api/admin/login/"), username=usuario.email, password=CLAVE) is None


def test_aislar_una_pyme_que_no_existe_falla(db):
    with pytest.raises(CommandError):
        call_command("aislar_pyme", "999999")


def de_servicio(cuenta, scope, pyme, **extra):
    cliente = APIClient()
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {firmar(cuenta, scope=scope, pyme=pyme, exp=int(time.time()) + 300, **extra)}")
    return cliente


def test_un_token_de_servicio_de_la_pyme_aislada_se_rechaza(pyme_a, pyme_b, maquina_a, maquina_b):
    aislar(pyme_a)
    cuerpo = lambda maquina: {"maquina_id": maquina.pk, "puntaje": 0.95}

    r = de_servicio("SA-03", "alertas:crear", pyme_a.pk).post("/api/interno/v1/alertas/", cuerpo(maquina_a), format="json")
    assert r.status_code == 401
    r = de_servicio("SA-03", "alertas:crear", pyme_b.pk).post("/api/interno/v1/alertas/", cuerpo(maquina_b), format="json")
    assert r.status_code == 201


def test_el_lote_de_riesgo_deja_de_recibir_las_maquinas_aisladas(pyme_a, pyme_b, maquina_a, maquina_b):
    aislar(pyme_a)
    r = de_servicio("SA-03", "maquinas:leer:todas", pyme_b.pk).get("/api/interno/v1/maquinas/")
    assert [m["pyme_id"] for m in r.json()["maquinas"]] == [pyme_b.pk]


def test_la_cola_de_diagnosticos_no_entrega_los_de_la_pyme_aislada(pyme_a, maquina_a):
    from rest_framework.request import Request
    from rest_framework.test import APIRequestFactory

    from aplicaciones.alertas.models import Alerta, Diagnostico
    from aplicaciones.internos.autenticacion import CuentaDeServicio
    from aplicaciones.internos.diagnosticos import base_de_diagnosticos

    alerta = Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje="0.90", umbral="0.70")
    Diagnostico.objects.create(pyme=pyme_a, alerta=alerta, estado="en_proceso", etapa="leyendo_datos", traza_id="")
    peticion = Request(APIRequestFactory().get("/"))
    peticion.user = CuentaDeServicio("SA-02", frozenset(), 0, plataforma=True)

    assert base_de_diagnosticos(peticion).count() == 1
    aislar(pyme_a)
    assert base_de_diagnosticos(peticion).count() == 0
