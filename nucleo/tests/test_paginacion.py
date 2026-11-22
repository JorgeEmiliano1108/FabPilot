"""DT-64 / API4:2025: la API del núcleo pagina, con un PAGE_SIZE máximo fijado (sin volcar toda la tabla)."""
from nucleo_comun.roles import Rol


def test_la_api_pagina_con_un_tamano_maximo(settings):
    assert "DEFAULT_PAGINATION_CLASS" in settings.REST_FRAMEWORK
    assert settings.REST_FRAMEWORK["PAGE_SIZE"] > 0
    assert settings.REST_FRAMEWORK["MAX_PAGE_SIZE"] <= 100


def test_una_lista_devuelve_la_forma_paginada(crear_usuario, cliente_de, pyme_a):
    from aplicaciones.activos.models import Maquina
    for i in range(4):
        Maquina.objects.sin_filtro_de_pyme().create(pyme=pyme_a, nombre=f"M-{i}", umbral=0.7)
    r = cliente_de(crear_usuario(Rol.ADMIN, pyme_a)).get("/api/v1/maquinas/")
    assert r.status_code == 200
    assert "count" in r.json() and "results" in r.json()
