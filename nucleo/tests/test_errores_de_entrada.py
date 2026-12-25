"""Hallazgos del fuzzing del OpenAPI (2026-12-25): una entrada mala del cliente nunca es un 500."""
import pytest

from nucleo_comun.roles import Rol

ALTAS = [
    ("/api/v1/maquinas/", {"nombre": "Torno repetido"}),
    ("/api/v1/componentes/", {"nombre": "Husillo", "tipo": "mecánico"}),
    ("/api/v1/repuestos/", {"nombre": "Rodamiento 6205", "precio": "900.00"}),
    ("/api/v1/fichas-modelo/", {"marca": "Haas", "modelo": "VF-2"}),
]


@pytest.fixture
def tecnico(crear_usuario, cliente_de, pyme_a):
    return cliente_de(crear_usuario(Rol.TECNICO, pyme_a))


@pytest.mark.parametrize("url,cuerpo", ALTAS)
def test_repetir_un_alta_responde_409_y_no_500(tecnico, url, cuerpo):
    assert tecnico.post(url, cuerpo, format="json").status_code == 201

    r = tecnico.post(url, cuerpo, format="json")

    assert r.status_code == 409, r.content
    assert "ya existe" in r.json()["detail"].lower()
    assert "constraint" not in r.content.decode().lower()  # no se filtran nombres internos


@pytest.mark.parametrize("consulta", ["offset=9223372036854775808", "offset=999999999999999999999", "limite=0&offset=-1"])
def test_un_offset_fuera_de_rango_devuelve_una_pagina_vacia(tecnico, consulta):
    r = tecnico.get(f"/api/v1/paros/?{consulta}")

    assert r.status_code == 200, r.content
    assert r.json()["paros"] == []


def test_un_offset_enorme_en_los_logs_no_es_un_500(crear_usuario, cliente_de):
    admin = cliente_de(crear_usuario(Rol.ADMINISTRADOR, None, email="admin@prueba.mx"))

    r = admin.get("/api/observacion/v1/logs/?offset=999999999999999999999")

    assert r.status_code == 200, r.content
