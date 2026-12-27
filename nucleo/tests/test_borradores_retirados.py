"""ADR 0069: las apps anteriores a la 0.1.5 siguen abriendo Borradores y lo ven vacío, sin poder hacer nada con ello."""
import pytest

from nucleo_comun.roles import Rol

URL = "/api/v1/borradores/"


def test_el_tecnico_ve_la_lista_vacia_y_no_puede_crear(crear_usuario, cliente_de, pyme_a):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))
    r = cliente.get(URL)
    assert r.status_code == 200 and r.json() == []
    assert cliente.post(URL, {}, format="json").status_code == 405


@pytest.mark.parametrize("ruta", ["1/aprobar/", "1/rechazar/", "1/pago/"])
def test_no_queda_ninguna_accion_de_compra(ruta, crear_usuario, cliente_de, pyme_a):
    assert cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).post(URL + ruta, {}, format="json").status_code == 404
