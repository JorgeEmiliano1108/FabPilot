"""Un PEM pegado en un formulario web (Render) se reconstruye; la validación de la clave sigue siendo de quien la carga."""
import pytest

from seguridad_servicio.pem import limpiar_pem

CUERPO = "A" * 80
CORRECTO = f"-----BEGIN PUBLIC KEY-----\n{CUERPO[:64]}\n{CUERPO[64:]}\n-----END PUBLIC KEY-----\n"


@pytest.mark.parametrize("deformado", [
    CORRECTO.replace("\n", "\\n"),
    CORRECTO.replace("\n", "\\\\n"),
    "\ufeff" + CORRECTO,
    CUERPO,
    f"  {CUERPO[:30]}\u00a0{CUERPO[30:]}\u200b ",
])
def test_reconstruye_el_pem(deformado):
    assert limpiar_pem(deformado, "PUBLIC KEY") == CORRECTO
