"""Admin de máquinas (ADR 0010, HU-02): permisos por rol y PYME fijada por el servidor. El admin está deshabilitado por defecto
(`ADMIN_HABILITADO`), así que se prueba el `ModelAdmin` directamente, llamándolo como lo hace Django: `has_view_permission` se invoca con y
sin objeto (auditoría 2026-11-09, R1: el alias anterior solo aceptaba la firma sin objeto y fallaba al abrir una máquina)."""
from decimal import Decimal

import pytest
from django.contrib import admin
from django.test import RequestFactory

from aplicaciones.activos.admin import MaquinaAdmin
from aplicaciones.activos.models import Maquina
from nucleo_comun.roles import Rol
from tests.matriz_de_acceso import ACCIONES

# Los roles salen de la Matriz §6.1 (datos generados), no de una copia del conjunto que usa admin.py: así el admin se compara con la fuente.
CONFIGURAN = {Rol(v) for v in ACCIONES["Registrar máquinas y umbrales por API (RF-03, ADR 0038)"]}


def peticion(usuario):
    r = RequestFactory().get("/api/admin/activos/maquina/")
    r.user = usuario
    return r


def usuario_de(rol, crear_usuario, pyme):
    return crear_usuario(rol, None if rol == Rol.OPERADOR_PLATAFORMA else pyme)


@pytest.mark.parametrize("rol", list(Rol), ids=lambda r: r.value)
def test_los_permisos_del_admin_dependen_del_rol_con_y_sin_objeto(rol, crear_usuario, pyme_a, maquina_a):
    ma, r = MaquinaAdmin(Maquina, admin.site), peticion(usuario_de(rol, crear_usuario, pyme_a))
    esperado = rol in CONFIGURAN
    assert bool(ma.has_module_permission(r)) is esperado
    assert bool(ma.has_view_permission(r)) is esperado
    assert bool(ma.has_view_permission(r, maquina_a)) is esperado        # la llamada que Django hace al abrir una máquina
    assert bool(ma.has_view_or_change_permission(r, maquina_a)) is esperado
    assert bool(ma.has_add_permission(r)) is esperado
    assert bool(ma.has_change_permission(r, maquina_a)) is esperado
    assert ma.has_delete_permission(r, maquina_a) is False               # nadie borra desde el admin


def test_un_usuario_inactivo_no_tiene_ningun_permiso(crear_usuario, pyme_a, maquina_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    u.is_active = False
    ma, r = MaquinaAdmin(Maquina, admin.site), peticion(u)
    assert not (ma.has_view_permission(r, maquina_a) or ma.has_change_permission(r, maquina_a) or ma.has_add_permission(r))


def test_el_admin_solo_lista_las_maquinas_de_su_pyme(crear_usuario, pyme_a, maquina_a, maquina_b):
    ma, r = MaquinaAdmin(Maquina, admin.site), peticion(crear_usuario(Rol.TECNICO, pyme_a))
    assert list(ma.get_queryset(r)) == [maquina_a]


def test_la_pyme_de_una_maquina_nueva_la_fija_el_servidor(crear_usuario, pyme_a, pyme_b):
    ma, r = MaquinaAdmin(Maquina, admin.site), peticion(crear_usuario(Rol.TECNICO, pyme_a))
    nueva = Maquina(nombre="Torno nuevo", umbral=Decimal("0.50"), pyme=pyme_b)   # un formulario manipulado intenta otra PYME
    ma.save_model(r, nueva, form=None, change=False)
    assert nueva.pyme == pyme_a and Maquina.objects.de(pyme_a).filter(nombre="Torno nuevo").exists()


def test_la_ruta_del_admin_no_se_publica_si_esta_deshabilitado(crear_usuario, cliente_de, pyme_a):
    """ADR 0010: el riesgo declarado es la superficie de ataque. Se prueba la URL, no solo el ModelAdmin."""
    from django.conf import settings

    assert settings.ADMIN_HABILITADO is False
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    assert cliente.get("/api/admin/").status_code == 404
