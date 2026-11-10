"""Reexporta el fixture `cliente` de test_api.py para que otros módulos de esta carpeta lo usen sin importarlo."""
from tests.integracion.test_api import cliente  # noqa: F401
