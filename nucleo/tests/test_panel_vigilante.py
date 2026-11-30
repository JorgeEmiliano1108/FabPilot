"""R-05 Vigilante de la aplicación: panel operativo, altas y bitácora sin datos de negocio (A01, A09)."""
import pytest

from nucleo_comun.roles import Rol

BASE = "/api/observacion/v1/"


@pytest.fixture
def vigilante(crear_usuario, cliente_de):
    return cliente_de(crear_usuario(Rol.OPERADOR_PLATAFORMA, None, email="vigilante@prueba.mx"))


def test_solo_el_vigilante_ve_el_panel(vigilante, crear_usuario, cliente_de, pyme_a):
    assert vigilante.get(BASE + "componentes/").status_code == 200
    assert cliente_de(crear_usuario(Rol.ADMIN, pyme_a, email="dueno@prueba.mx")).get(BASE + "componentes/").status_code == 403
    assert cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="tecnico-panel@prueba.mx")).get(BASE + "componentes/").status_code == 403


def test_el_vigilante_puede_listar_usuarios_y_sin_campos_secretos(vigilante, crear_usuario, pyme_a):
    crear_usuario(Rol.ADMIN, pyme_a, email="dueno-listado@prueba.mx")
    crear_usuario(Rol.TECNICO, pyme_a, email="tecnico-listado@prueba.mx")

    respuesta = vigilante.get(BASE + "usuarios/")

    assert respuesta.status_code == 200
    usuarios = respuesta.json()["usuarios"]
    correos = {u["correo"] for u in usuarios}
    assert {"vigilante@prueba.mx", "dueno-listado@prueba.mx", "tecnico-listado@prueba.mx"} <= correos
    assert all(set(u) == {"correo", "rol", "pyme", "activo", "creado"} for u in usuarios)
    assert "password" not in respuesta.content.decode()


def test_el_vigilante_crea_pyme_usuario_y_maquina_con_bitacora(vigilante):
    pyme = vigilante.post(BASE + "pymes/", {"nombre": "PYME Nueva", "limite_monto": "1000.00"}, format="json")
    assert pyme.status_code == 201, pyme.content

    usuario = vigilante.post(BASE + "usuarios/", {
        "email": "nuevo@prueba.mx", "password": "Clave-segura-1234!", "nombre": "Ana López", "rol": "R-04", "pyme": pyme.json()["id"],
    }, format="json")
    assert usuario.status_code == 201, usuario.content
    assert "password" not in usuario.json()

    maquina = vigilante.post(BASE + "maquinas/", {
        "pyme": pyme.json()["id"], "nombre": "Prensa 9", "umbral": "0.70", "numero_serie": "SN-9",
    }, format="json")
    assert maquina.status_code == 201, maquina.content

    entradas = vigilante.get(BASE + "bitacora/").json()["entradas"]
    assert [e["accion"] for e in entradas][:3] == ["crear máquina", "crear usuario", "crear pyme"]


def test_la_bitacora_del_panel_no_expone_correos(vigilante):
    vigilante.post(BASE + "pymes/", {"nombre": "PYME Correo", "limite_monto": "1000.00"}, format="json")
    texto = vigilante.get(BASE + "bitacora/").content.decode()
    assert "@" not in texto
