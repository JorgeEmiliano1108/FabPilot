"""RNF-03 / Matriz §6.1: denegar por defecto. P-S03, P-S07, P-S10 (una denegación por permiso)."""
from datetime import timedelta

import pytest
from django.urls import get_resolver
from django.utils import timezone
from rest_framework.test import APIClient

from nucleo_comun.permisos import DenegarPorDefecto
from nucleo_comun.roles import Rol

LEEN_MAQUINAS = {Rol.ADMIN, Rol.TECNICO}  # Supuesto: R-04 la lee por la caché de RF-13 (§6.5)


def test_sin_token_es_401(db):
    assert APIClient().get("/api/v1/maquinas/").status_code == 401


@pytest.mark.parametrize("rol", [r for r in Rol if r != Rol.OPERADOR_PLATAFORMA])
def test_lectura_de_maquinas_segun_rol(rol, crear_usuario, cliente_de, pyme_a, maquina_a):
    r = cliente_de(crear_usuario(rol, pyme_a)).get("/api/v1/maquinas/")
    assert r.status_code == (200 if rol in LEEN_MAQUINAS else 403)


def test_operador_de_plataforma_no_ve_datos_de_negocio(crear_usuario, cliente_de, maquina_a):
    r = cliente_de(crear_usuario(Rol.OPERADOR_PLATAFORMA, None)).get("/api/v1/maquinas/")
    assert r.status_code == 403


def test_la_maquina_expone_solo_campos_explicitos(crear_usuario, cliente_de, pyme_a, maquina_a):
    r = cliente_de(crear_usuario(Rol.ADMIN, pyme_a)).get("/api/v1/maquinas/")
    assert set(r.json()["results"][0]) == {"id", "nombre", "umbral"}  # API3:2023: sin pyme ni otros campos


@pytest.mark.parametrize("rol,esperado", [(Rol.ADMIN, 201), (Rol.TECNICO, 403)])
def test_alta_de_maquinas_segun_rol(rol, esperado, crear_usuario, cliente_de, pyme_a):
    # Matriz §6.1: registrar máquinas y umbrales es solo R-01; el alta por API la cubre test_alta_maquinas.py.
    cuerpo = {"nombre": "x", "numero_serie": "SN-PERMISOS", "umbral": "0.5"}
    r = cliente_de(crear_usuario(rol, pyme_a)).post("/api/v1/maquinas/", cuerpo, format="json")
    assert r.status_code == esperado


@pytest.mark.parametrize("rol,esperado", [
    (Rol.TECNICO, 200), (Rol.ADMIN, 403),
])
def test_sincronizar_paros_solo_para_el_tecnico(rol, esperado, crear_usuario, cliente_de, pyme_a, maquina_a):
    """RF-13 / WP-08: el lote ya está implementado; el permiso sigue siendo solo R-04."""
    ahora = timezone.now().replace(microsecond=0)
    lote = {"paros": [{
        "uuid_cliente": "99999999-9999-4999-8999-999999999999",
        "maquina_id": maquina_a.pk,
        "inicio": (ahora - timedelta(hours=1)).isoformat(),
        "fin": None, "tipo": "no_planificado", "causa": "Ruido",
        "captured_at": ahora.isoformat(),
    }]}
    r = cliente_de(crear_usuario(rol, pyme_a)).post("/api/v1/paros/sincronizar/", lote, format="json")
    assert r.status_code == esperado


def test_ninguna_vista_queda_con_el_permiso_por_defecto():
    """Prueba de arquitectura: toda vista DRF declara sus permisos; ninguna depende de DenegarPorDefecto."""
    def vistas(patrones):
        for p in patrones:
            if hasattr(p, "url_patterns"):
                yield from vistas(p.url_patterns)
            else:
                yield p.callback
    for cb in vistas(get_resolver().url_patterns):
        clase = getattr(cb, "cls", None) or getattr(cb, "view_class", None)
        if clase is None or not hasattr(clase, "permission_classes"):
            continue
        if clase.__module__.startswith(("drf_spectacular", "django.contrib")):
            continue
        assert DenegarPorDefecto not in clase.permission_classes, clase
