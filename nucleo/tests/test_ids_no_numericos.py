"""A10:2025: un identificador que no es numérico es un dato inválido del cliente, no un error del servidor."""
import pytest

from nucleo_comun.roles import Rol


@pytest.mark.parametrize("metodo,url", [
    ("get", "/api/v1/notificaciones/abc/"),
    ("get", "/api/v1/paros/abc/"),
    ("get", "/api/v1/componentes/abc/"),
    ("get", "/api/v1/alertas/abc/"),
    ("patch", "/api/v1/paros/abc/cerrar/"),
    ("patch", "/api/v1/paros/abc/corregir/"),
    ("post", "/api/v1/notificaciones/abc/leer/"),
    ("post", "/api/v1/componentes/abc/desactivar/"),
    ("post", "/api/v1/repuestos/abc/desactivar/"),
])
def test_un_id_no_numerico_da_404_y_no_500(crear_usuario, cliente_de, pyme_a, metodo, url):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a, email="ids-no-numericos@prueba.mx"))
    respuesta = getattr(cliente, metodo)(url, {"fin": "2026-11-30T10:00:00Z"}, format="json")
    assert respuesta.status_code == 404, (url, respuesta.content)
