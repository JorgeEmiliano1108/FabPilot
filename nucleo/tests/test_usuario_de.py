"""`usuario_de` entrega el Usuario autenticado de la petición y no deja pasar a un anónimo aunque falte el permiso."""
from types import SimpleNamespace

import pytest
from django.contrib.auth.models import AnonymousUser
from rest_framework.exceptions import NotAuthenticated, PermissionDenied

from aplicaciones.cuentas.autenticado import pyme_del_usuario, pyme_id_del_usuario, usuario_de
from aplicaciones.cuentas.models import Usuario
from aplicaciones.pymes.models import Pyme


def test_devuelve_el_usuario_autenticado():
    usuario = Usuario(email="a@prueba.mx")

    assert usuario_de(SimpleNamespace(user=usuario)) is usuario


@pytest.mark.parametrize("quien", [AnonymousUser(), None, SimpleNamespace(pk=1)])
def test_un_anonimo_o_una_cuenta_de_servicio_es_401(quien):
    with pytest.raises(NotAuthenticated):
        usuario_de(SimpleNamespace(user=quien))


def test_la_pyme_sale_del_usuario():
    pyme = Pyme(nombre="Taller")

    assert pyme_del_usuario(SimpleNamespace(user=Usuario(email="a@prueba.mx", pyme=pyme))) is pyme


def test_un_usuario_sin_pyme_es_403_y_no_un_fallo():
    with pytest.raises(PermissionDenied):
        pyme_del_usuario(SimpleNamespace(user=Usuario(email="plataforma@prueba.mx", pyme=None)))


def test_el_id_de_la_pyme_sale_sin_cargarla():
    assert pyme_id_del_usuario(SimpleNamespace(user=Usuario(email="a@prueba.mx", pyme_id=7))) == 7


def test_un_usuario_sin_pyme_no_tiene_id_de_pyme():
    with pytest.raises(PermissionDenied):
        pyme_id_del_usuario(SimpleNamespace(user=Usuario(email="plataforma@prueba.mx", pyme_id=None)))
