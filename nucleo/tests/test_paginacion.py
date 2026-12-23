"""DT-64 / API4:2025: las listas de la API del núcleo paginan y no entregan toda la tabla."""
from django.conf import settings
from rest_framework.test import APIClient

from nucleo_comun.roles import Rol


def test_la_configuracion_fija_pagina_y_tope():
    assert "DEFAULT_PAGINATION_CLASS" in settings.REST_FRAMEWORK
    assert settings.REST_FRAMEWORK["PAGE_SIZE"] > 0
    assert 0 < settings.REST_FRAMEWORK["MAX_PAGE_SIZE"] <= 100


def test_una_lista_devuelve_count_y_results(crear_usuario, pyme_a):
    from aplicaciones.activos.models import Maquina

    for i in range(4):
        Maquina.objects.sin_filtro_de_pyme().create(pyme=pyme_a, nombre=f"M-{i}", umbral=0.7)

    cliente = APIClient()
    cliente.force_authenticate(user=crear_usuario(Rol.TECNICO, pyme_a))
    r = cliente.get("/api/v1/maquinas/")
    assert r.status_code == 200, r.content
    cuerpo = r.json()
    assert cuerpo["count"] == 4
    assert len(cuerpo["results"]) == 4


def test_page_size_mayor_al_tope_se_recorta(crear_usuario, pyme_a):
    from aplicaciones.activos.models import Maquina

    for i in range(3):
        Maquina.objects.sin_filtro_de_pyme().create(pyme=pyme_a, nombre=f"M-{i}", umbral=0.7)

    cliente = APIClient()
    cliente.force_authenticate(user=crear_usuario(Rol.TECNICO, pyme_a))
    r = cliente.get("/api/v1/maquinas/?page_size=500")
    assert r.status_code == 200, r.content
    assert len(r.json()["results"]) <= settings.REST_FRAMEWORK["MAX_PAGE_SIZE"]
