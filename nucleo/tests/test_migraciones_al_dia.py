"""Los modelos y las migraciones no divergen: un modelo cambiado sin su migración rompe aquí y no en el despliegue."""
from io import StringIO

from django.core.management import call_command


def test_no_faltan_migraciones(db):
    salida = StringIO()
    try:
        call_command("makemigrations", "--check", "--dry-run", stdout=salida)
    except SystemExit as e:
        raise AssertionError(f"faltan migraciones:\n{salida.getvalue()}") from e
