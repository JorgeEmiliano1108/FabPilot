"""RF-01 (esqueleto). La política completa (bloqueo tras 5 intentos) llega con HU-01."""
import jwt
from django.conf import settings
from rest_framework.test import APIClient

from nucleo_comun.roles import Rol
from tests.conftest import CLAVE


def test_emite_token_de_acceso_y_refresco(crear_usuario, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    r = APIClient().post("/api/v1/auth/token/", {"email": u.email, "password": CLAVE}, format="json")
    assert r.status_code == 200 and {"access", "refresh"} <= set(r.json())
    assert jwt.decode(r.json()["access"], options={"verify_signature": False, "verify_aud": False})["rol"] == "R-04"


def test_credenciales_incorrectas_son_401_sin_pistas(crear_usuario, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    r = APIClient().post("/api/v1/auth/token/", {"email": u.email, "password": "mal"}, format="json")
    assert r.status_code == 401
    assert "password" not in str(r.json()).lower()


def test_tiempos_por_defecto_son_15_min_y_8_horas():
    assert settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds() == 15 * 60
    assert settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds() == 8 * 3600


def test_el_refresco_entrega_un_acceso_nuevo(crear_usuario, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    c = APIClient()
    refresco = c.post("/api/v1/auth/token/", {"email": u.email, "password": CLAVE}, format="json").json()["refresh"]
    r = c.post("/api/v1/auth/refresh/", {"refresh": refresco}, format="json")
    assert r.status_code == 200 and "access" in r.json()


def test_un_usuario_inactivo_no_obtiene_token(crear_usuario, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    u.is_active = False
    u.save()
    r = APIClient().post("/api/v1/auth/token/", {"email": u.email, "password": CLAVE}, format="json")
    assert r.status_code == 401
