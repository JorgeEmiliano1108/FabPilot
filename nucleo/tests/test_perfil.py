"""PL-28 / DU-3 / RF-01 / RF-02: `GET /api/v1/auth/yo/` entrega a la app quién es la persona (nombre, rol y nombre de su PYME) para mostrar la
sesión. Solo describe a quien llama: no hay ningún identificador en la URL, así que no hay objeto ajeno que pedir. No devuelve correo ni claves."""
import pytest
from rest_framework.test import APIClient

from nucleo_comun.roles import Rol
from tests.claves import token as firmar

URL = "/api/v1/auth/yo/"


@pytest.mark.parametrize("rol", [r for r in Rol if r != Rol.ADMINISTRADOR], ids=lambda r: r.value)
def test_cada_rol_de_una_pyme_ve_su_nombre_su_rol_y_su_pyme(rol, crear_usuario, cliente_de, pyme_a):
    u = crear_usuario(rol, pyme_a)
    r = cliente_de(u).get(URL)
    assert r.status_code == 200
    assert r.json() == {"nombre": u.nombre, "rol": rol.value, "pyme": pyme_a.nombre, "asistente_habilitado": False, "debe_cambiar_clave": False}


def test_el_operador_de_plataforma_no_tiene_pyme(crear_usuario, cliente_de):
    u = crear_usuario(Rol.ADMINISTRADOR, None)
    assert cliente_de(u).get(URL).json() == {"nombre": u.nombre, "rol": "R-05", "pyme": None, "asistente_habilitado": False, "debe_cambiar_clave": False}


def test_muestra_la_pyme_de_quien_llama_y_no_la_de_otra(crear_usuario, cliente_de, pyme_a, pyme_b):
    assert cliente_de(crear_usuario(Rol.TECNICO, pyme_b, "b@prueba.mx")).get(URL).json()["pyme"] == pyme_b.nombre
    assert cliente_de(crear_usuario(Rol.TECNICO, pyme_a, "a@prueba.mx")).get(URL).json()["pyme"] == pyme_a.nombre


def test_no_devuelve_ningun_dato_de_mas(crear_usuario, cliente_de, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    texto = cliente_de(u).get(URL).text
    assert u.email not in texto and "password" not in texto.lower() and set(cliente_de(u).get(URL).json()) == {"nombre", "rol", "pyme", "asistente_habilitado", "debe_cambiar_clave"}


def test_sin_credenciales_es_401():
    assert APIClient().get(URL).status_code == 401


def test_un_token_de_servicio_es_401(pyme_a):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION="Bearer " + firmar("SA-02", scope="borradores:decidir", pyme=pyme_a.pk))
    assert c.get(URL).status_code == 401


def test_un_usuario_desactivado_con_token_vigente_es_401(crear_usuario, cliente_de, pyme_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    c = cliente_de(u)
    u.is_active = False
    u.save()
    assert c.get(URL).status_code == 401


@pytest.mark.parametrize("metodo", ["post", "put", "patch", "delete"])
def test_solo_se_puede_leer(metodo, crear_usuario, cliente_de, pyme_a):
    r = getattr(cliente_de(crear_usuario(Rol.TECNICO, pyme_a)), metodo)(URL, {}, format="json")
    assert r.status_code == 405


@pytest.mark.parametrize("habilitado", [True, False])
def test_dice_si_el_asistente_esta_habilitado_para_no_ofrecer_un_chat_apagado(habilitado, settings, crear_usuario, cliente_de, pyme_a):
    settings.CONVERSACION_HABILITADA = habilitado
    assert cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).get(URL).json()["asistente_habilitado"] is habilitado
