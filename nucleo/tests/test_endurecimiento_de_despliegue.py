"""DT-05 / A02:2025: `check --deploy` sin avisos de seguridad en configuración de producción.

El proxy C-02 termina TLS y fija `X-Forwarded-Proto`; Django debe confiar solo en esa cabecera y
no abrir sus propias cookies ni redirecciones por debajo del proxy.
"""
from io import StringIO

from django.conf import settings
from django.core.management import call_command


def test_las_opciones_de_seguridad_de_despliegue_estan_activas(settings):
    settings.SEGURIDAD_SSL_REDIRECT = True
    settings.SECURE_SSL_REDIRECT = True
    assert settings.SECURE_HSTS_SECONDS > 0
    assert settings.SECURE_HSTS_INCLUDE_SUBDOMAINS is True
    assert settings.SECURE_HSTS_PRELOAD is True
    assert settings.SECURE_SSL_REDIRECT is True
    assert settings.SESSION_COOKIE_HTTPONLY is True
    assert settings.SESSION_COOKIE_SAMESITE == "Lax"
    assert settings.CSRF_COOKIE_HTTPONLY is True
    assert settings.CSRF_TRUSTED_ORIGINS


def test_check_deploy_sin_avisos_de_seguridad(settings):
    settings.SECRET_KEY = "clave-de-prueba-con-suficiente-entropia-y-longitud-2026"  # W009 depende del valor, no del código
    settings.SECURE_SSL_REDIRECT = True                              # como en produccion, detras de C-02
    salida = StringIO()
    call_command("check", deploy=True, stdout=salida, stderr=salida)
    assert "security.W" not in salida.getvalue()
