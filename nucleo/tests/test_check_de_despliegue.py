"""DT-05 (A02:2025): `check --deploy` no deja avisos de seguridad; lo que se silencia está justificado en `settings.py`."""
import secrets

from django.core.checks import Tags, run_checks


def test_la_configuracion_de_despliegue_no_deja_avisos_de_seguridad(settings):
    settings.SECRET_KEY = secrets.token_urlsafe(64)
    settings.DEBUG = False
    avisos = run_checks(tags=[Tags.security], include_deployment_checks=True)
    assert [a.id for a in avisos if not a.is_silenced()] == []
