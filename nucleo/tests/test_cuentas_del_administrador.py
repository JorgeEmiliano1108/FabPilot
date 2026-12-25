"""DT-135 · R-05 desactiva, reactiva y restablece cuentas, y la cuenta afectada pierde el acceso de inmediato (A07)."""
import pytest
from rest_framework.test import APIClient

from nucleo_comun.roles import Rol

from aplicaciones.observacion.models import EntradaDePlataforma

from .conftest import CLAVE

BASE = "/api/observacion/v1/usuarios/"


@pytest.fixture
def administrador(crear_usuario):
    return crear_usuario(Rol.ADMINISTRADOR, None, email="administrador@prueba.mx")


@pytest.fixture
def tecnico(crear_usuario, pyme_a):
    return crear_usuario(Rol.TECNICO, pyme_a, email="tecnico@prueba.mx")


def acceder(usuario, clave=CLAVE):
    return APIClient().post("/api/v1/auth/token/", {"email": usuario.email, "password": clave}, format="json")


def cliente_con(acceso):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {acceso}")
    return c


def cambiar_estado(cliente, usuario, activo):
    return cliente.post(f"{BASE}{usuario.pk}/estado/", {"activo": activo}, format="json")


def test_desactivar_corta_la_sesion_abierta_y_reactivar_no_la_devuelve(cliente_de, administrador, tecnico):
    sesion = acceder(tecnico).json()
    panel = cliente_de(administrador)

    r = cambiar_estado(panel, tecnico, False)

    assert r.status_code == 200, r.content
    assert r.json() == {"id": tecnico.pk, "activo": False}
    assert cliente_con(sesion["access"]).get("/api/v1/auth/yo/").status_code == 401
    assert acceder(tecnico).status_code == 401

    assert cambiar_estado(panel, tecnico, True).status_code == 200
    assert acceder(tecnico).status_code == 200
    refresco = APIClient().post("/api/v1/auth/refresh/", {"refresh": sesion["refresh"]}, format="json")
    assert refresco.status_code == 401, "el refresh anterior a la desactivación no debe revivir"
    assert cliente_con(sesion["access"]).get("/api/v1/auth/yo/").status_code == 401, "ni el acceso anterior"
    acciones = list(EntradaDePlataforma.objects.values_list("accion", "referencia"))
    assert ("desactivar usuario", f"usuario:{tecnico.pk}") in acciones
    assert ("reactivar usuario", f"usuario:{tecnico.pk}") in acciones


def test_nadie_se_desactiva_a_si_mismo(cliente_de, administrador):
    r = cambiar_estado(cliente_de(administrador), administrador, False)
    assert r.status_code == 400
    administrador.refresh_from_db()
    assert administrador.is_active


def test_un_tecnico_no_cambia_cuentas(cliente_de, tecnico, administrador):
    assert cambiar_estado(cliente_de(tecnico), administrador, False).status_code == 403


def test_el_listado_identifica_cada_cuenta_y_marca_la_propia(cliente_de, administrador, tecnico):
    filas = cliente_de(administrador).get(BASE + "listado/").json()["results"]
    assert {(f["id"], f["propia"]) for f in filas} == {(administrador.pk, True), (tecnico.pk, False)}


NUEVA = "temporal-muy-larga-77"


def restablecer(cliente, usuario, clave):
    return cliente.post(f"{BASE}{usuario.pk}/clave/", {"password": clave}, format="json")


def test_restablecer_cambia_la_clave_y_corta_las_sesiones(cliente_de, administrador, tecnico):
    sesion = acceder(tecnico).json()

    r = restablecer(cliente_de(administrador), tecnico, NUEVA)

    assert r.status_code == 200, r.content
    assert NUEVA not in r.content.decode()
    assert cliente_con(sesion["access"]).get("/api/v1/auth/yo/").status_code == 401
    refresco = APIClient().post("/api/v1/auth/refresh/", {"refresh": sesion["refresh"]}, format="json")
    assert refresco.status_code == 401
    assert acceder(tecnico).status_code == 401
    assert acceder(tecnico, NUEVA).status_code == 200
    entrada = EntradaDePlataforma.objects.get(accion="restablecer contraseña")
    assert entrada.referencia == f"usuario:{tecnico.pk}"


def test_restablecer_aplica_las_validaciones_del_alta(cliente_de, administrador, tecnico):
    assert restablecer(cliente_de(administrador), tecnico, "123").status_code == 400
    assert acceder(tecnico).status_code == 200


def test_la_contrasena_propia_no_se_restablece_aqui(cliente_de, administrador):
    assert restablecer(cliente_de(administrador), administrador, NUEVA).status_code == 400


def test_un_tecnico_no_restablece_contrasenas(cliente_de, tecnico, administrador):
    assert restablecer(cliente_de(tecnico), administrador, NUEVA).status_code == 403
