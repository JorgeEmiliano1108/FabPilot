"""DT-63: los JWT de usuario se firman con una clave propia, distinta del SECRET_KEY de Django.

Así una filtración de la clave de sesiones no compromete también los tokens (A04:2025).
"""
import ast
from pathlib import Path

import jwt
import pytest
from django.conf import settings


def test_la_clave_de_firma_no_es_la_de_sesiones(settings):
    settings.SIGNING_KEY = "clave-de-firma-distinta-con-al-menos-32-bytes"
    access = jwt.encode({"user_id": "1"}, settings.SIGNING_KEY, algorithm="HS256")

    claims = jwt.decode(access, settings.SIGNING_KEY, algorithms=["HS256"])
    assert claims["user_id"] == "1"

    with pytest.raises(jwt.InvalidSignatureError):
        jwt.decode(access, settings.SECRET_KEY, algorithms=["HS256"])


def test_simplejwt_usa_la_misma_signing_key():
    assert settings.SIGNING_KEY
    assert settings.SIMPLE_JWT["SIGNING_KEY"] == settings.SIGNING_KEY


def test_signing_key_viene_de_su_propia_variable_y_no_de_secret_key():
    from config import settings as modulo

    arbol = ast.parse(Path(modulo.__file__).read_text())
    asignaciones = {
        n.targets[0].id: ast.unparse(n.value)
        for n in arbol.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
    }
    assert "DJANGO_SIGNING_KEY" in asignaciones["SIGNING_KEY"]
    assert asignaciones["SIGNING_KEY"] != asignaciones["SECRET_KEY"]
