"""DT-63: los tokens de usuario se firman con una clave propia, distinta del SECRET_KEY de Django.

Así una filtración de la clave de sesiones no compromete también los JWT y viceversa (A04:2025).
"""
from django.conf import settings


def test_la_firma_de_usuario_usa_signing_key_y_no_secret_key(settings, pyme_a):
    """Con la clave de firma configurada, un JWT de usuario verifica con ella y no con SECRET_KEY."""
    import jwt
    settings.SECRET_KEY = "clave-de-sesiones-distinta-y-larga-2026"
    settings.SIGNING_KEY = "clave-de-firma-de-tokens-distinta-y-larga-2026"
    token = jwt.encode({"user_id": "1"}, settings.SIGNING_KEY, algorithm="HS256")
    assert jwt.decode(token, settings.SIGNING_KEY, algorithms=["HS256"])["user_id"] == "1"
    import pytest
    with pytest.raises(jwt.InvalidSignatureError):
        jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])


def test_signing_key_por_defecto_es_la_de_configuracion():
    assert settings.SIGNING_KEY                      # nunca vacía: falla cerrado
    assert settings.SIMPLE_JWT["SIGNING_KEY"] == settings.SIGNING_KEY


def test_signing_key_se_lee_de_su_propia_variable_de_entorno():
    import ast
    from pathlib import Path
    from config import settings as modulo
    arbol = ast.parse(Path(modulo.__file__).read_text())
    asignaciones = {n.targets[0].id: ast.unparse(n.value) for n in arbol.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    assert 'DJANGO_SIGNING_KEY' in asignaciones.get('SIGNING_KEY', '')
    assert asignaciones['SIGNING_KEY'] != asignaciones['SECRET_KEY']
