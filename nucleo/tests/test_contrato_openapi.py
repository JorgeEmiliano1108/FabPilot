"""El contrato OpenAPI declara lo que la API realmente hace (H-09, H-13).

Se genera el esquema en memoria y se afirma sobre operaciones concretas: un contrato que
sobredeclara códigos enseña al cliente a esperar errores que nunca llegan y oculta los que sí.
"""
import pytest
from drf_spectacular.generators import SchemaGenerator


@pytest.fixture(scope="module")
def esquema():
    return SchemaGenerator().get_schema(request=None, public=True)


def test_toda_operacion_con_cuerpo_declara_el_400_de_validacion(esquema):
    con_cuerpo = [(ruta, metodo, operacion) for ruta, operaciones in esquema["paths"].items()
                  for metodo, operacion in operaciones.items() if "requestBody" in operacion]
    assert con_cuerpo
    faltan = [f"{metodo.upper()} {ruta}" for ruta, metodo, operacion in con_cuerpo
              if "400" not in operacion["responses"]]
    assert not faltan, faltan


def test_el_webhook_publico_no_declara_401_ni_403(esquema):
    respuestas = esquema["paths"]["/api/webhooks/stripe/"]["post"]["responses"]
    assert "401" not in respuestas and "403" not in respuestas


def test_el_pago_declara_los_errores_que_emite(esquema):
    """La vista responde 409 (borrador sin aprobar) y 503 (Stripe sin configurar): el contrato debe decirlo."""
    respuestas = esquema["paths"]["/api/v1/borradores/{borrador_id}/pago/"]["post"]["responses"]
    assert "409" in respuestas and "503" in respuestas


def test_las_rutas_con_sesion_declaran_como_se_autentican(esquema):
    """Sin `security`, un cliente del contrato no sabe que debe enviar el token (pasó al sustituir la autenticación, DT-42)."""
    for ruta, metodo in (("/api/v1/auth/yo/", "get"), ("/api/v1/paros/", "get"),
                         ("/api/observacion/v1/componentes/", "get"), ("/api/v1/recomendaciones/", "post")):
        assert esquema["paths"][ruta][metodo].get("security") == [{"jwtAuth": []}], ruta
