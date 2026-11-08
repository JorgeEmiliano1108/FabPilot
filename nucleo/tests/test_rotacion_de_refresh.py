"""RF-01 / DT-04 (A07:2025, API2:2023): el refresh rota en cada uso y uno ya usado, o cerrado con el cierre de sesión, no vuelve a servir
(lista negra). Sin rotación un refresh robado valdría las 8 h enteras sin que nadie lo notara."""
import pytest
from rest_framework.test import APIClient

from nucleo_comun.roles import Rol
from tests.conftest import CLAVE

ACCESO, REFRESCO, SALIDA = "/api/v1/auth/token/", "/api/v1/auth/refresh/", "/api/v1/auth/logout/"


def iniciar(usuario):
    return APIClient().post(ACCESO, {"email": usuario.email, "password": CLAVE}, format="json").json()["refresh"]


def refrescar(refresh):
    return APIClient().post(REFRESCO, {"refresh": refresh}, format="json")


def test_un_refresh_usado_no_se_puede_reutilizar(crear_usuario, pyme_a):
    refresh = iniciar(crear_usuario(Rol.TECNICO, pyme_a))
    primero = refrescar(refresh)
    assert primero.status_code == 200 and primero.json()["refresh"] != refresh
    assert refrescar(refresh).status_code == 401


def test_el_refresh_nuevo_funciona_y_se_vuelve_a_rotar(crear_usuario, pyme_a):
    refresh = iniciar(crear_usuario(Rol.TECNICO, pyme_a))
    segundo = refrescar(refresh).json()["refresh"]
    tercero = refrescar(segundo)
    assert tercero.status_code == 200 and tercero.json()["refresh"] not in (refresh, segundo)
    assert refrescar(segundo).status_code == 401           # cada eslabón sirve una sola vez


def test_el_acceso_que_entrega_el_refresco_sirve(crear_usuario, pyme_a):
    usuario = crear_usuario(Rol.TECNICO, pyme_a)
    acceso = refrescar(iniciar(usuario)).json()["access"]
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {acceso}")
    assert c.get("/api/v1/maquinas/").status_code == 200


def test_el_cierre_de_sesion_invalida_el_refresh(crear_usuario, pyme_a):
    refresh = iniciar(crear_usuario(Rol.TECNICO, pyme_a))
    assert APIClient().post(SALIDA, {"refresh": refresh}, format="json").status_code == 200
    assert refrescar(refresh).status_code == 401
    assert APIClient().post(SALIDA, {"refresh": refresh}, format="json").status_code == 401   # ya cerrado


def test_el_cierre_de_sesion_no_invalida_otras_sesiones(crear_usuario, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    uno, otro = iniciar(u), iniciar(u)
    APIClient().post(SALIDA, {"refresh": uno}, format="json")
    assert refrescar(otro).status_code == 200


@pytest.mark.parametrize("cuerpo", [{}, {"refresh": ""}, {"refresh": "no-es-un-token"}, {"refresh": None}])
def test_el_cierre_de_sesion_con_basura_no_rompe(db, cuerpo):
    assert APIClient().post(SALIDA, cuerpo, format="json").status_code in (400, 401)


def test_un_token_de_acceso_no_sirve_como_refresh(crear_usuario, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    acceso = APIClient().post(ACCESO, {"email": u.email, "password": CLAVE}, format="json").json()["access"]
    assert refrescar(acceso).status_code == 401


def test_un_usuario_desactivado_no_puede_refrescar(crear_usuario, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    refresh = iniciar(u)
    u.is_active = False
    u.save()
    assert refrescar(refresh).status_code == 401


def test_un_usuario_borrado_da_401_y_no_un_500(crear_usuario, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    refresh = iniciar(u)
    u.delete()
    assert refrescar(refresh).status_code == 401


def test_dos_peticiones_simultaneas_con_el_mismo_refresh_solo_obtienen_un_refresh_nuevo(crear_usuario, pyme_a, monkeypatch):
    """Se simula la carrera: la segunda petición ya pasó la comprobación de la lista negra antes de que la primera la escribiera."""
    from rest_framework_simplejwt.tokens import RefreshToken
    refresh = iniciar(crear_usuario(Rol.TECNICO, pyme_a))
    assert refrescar(refresh).status_code == 200
    monkeypatch.setattr(RefreshToken, "check_blacklist", lambda self: None)
    assert refrescar(refresh).status_code == 401


def test_la_configuracion_que_simplejwt_no_verifica_por_si_solo():
    """Sin la app `token_blacklist` instalada, simplejwt ignora la lista negra sin avisar (captura AttributeError): lo fija esta prueba."""
    from django.conf import settings
    assert "rest_framework_simplejwt.token_blacklist" in settings.INSTALLED_APPS
