"""Reexporta el fixture `entorno` de test_api.py para que otros módulos de esta carpeta lo usen sin importarlo."""
from tests.integracion.test_api import entorno  # noqa: F401
