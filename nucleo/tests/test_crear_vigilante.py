"""R-05: el Vigilante de la demo se crea con la clave del despliegue, sin imprimirla."""
from django.core.management import call_command
from io import StringIO

from aplicaciones.cuentas.models import Usuario
from aplicaciones.observacion.management.commands.crear_vigilante import CORREO


def test_crear_vigilante_usa_la_clave_del_entorno(monkeypatch, db):
    monkeypatch.setenv("DEMO_CLAVE", "Clave-demo-1234!")
    salida = StringIO()
    call_command("crear_vigilante", stdout=salida)

    usuario = Usuario.objects.get(email=CORREO)
    assert usuario.rol == "R-05" and usuario.pyme is None
    assert usuario.check_password("Clave-demo-1234!")
    assert "Clave-demo" not in salida.getvalue()
    assert CORREO in salida.getvalue()
