"""Descargador HTTP: robots acotado y con el User-agent propio (DT-96)."""
import httpx
import pytest

from ms_ingesta.adaptadores.salida.descargador import DescargadorHttp
from ms_ingesta.dominio.errores import FuenteNoPermitida

HOST = "manuales.ejemplo.mx"
BASE = f"https://{HOST}"
PAGINA = (200, b"<html><body><p>Manual</p></body></html>", "text/html")


def descargador(rutas):
    def responder(peticion):
        estado, cuerpo, tipo = rutas.get(peticion.url.path, (404, b"", "text/plain"))
        return httpx.Response(estado, content=cuerpo, headers={"content-type": tipo})

    return DescargadorHttp({HOST}, cliente=httpx.Client(
        transport=httpx.MockTransport(responder), follow_redirects=False))


def test_robots_con_el_user_agent_propio_deniega():
    d = descargador({"/robots.txt": (200, b"User-agent: FabPilotBot\nDisallow: /privado", "text/plain"),
                     "/privado/x": PAGINA, "/publico": PAGINA})
    assert d.descargar(f"{BASE}/publico")[1] == "text/html"
    with pytest.raises(FuenteNoPermitida, match="robots_denegado"):
        d.descargar(f"{BASE}/privado/x")


def test_robots_generico_sigue_aplicando():
    d = descargador({"/robots.txt": (200, b"User-agent: *\nDisallow: /privado", "text/plain"),
                     "/privado/x": PAGINA})
    with pytest.raises(FuenteNoPermitida, match="robots_denegado"):
        d.descargar(f"{BASE}/privado/x")


def test_robots_mas_grande_que_el_tope_falla_cerrado():
    robots = b"User-agent: *\nDisallow:\n" + b"#" + b"x" * 1_000_000
    d = descargador({"/robots.txt": (200, robots, "text/plain"), "/publico": PAGINA})
    with pytest.raises(FuenteNoPermitida, match="robots_denegado"):
        d.descargar(f"{BASE}/publico")
