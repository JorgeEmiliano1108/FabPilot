"""Arranque de C-10. Sin secretos en variables de entorno: claves y DB se leen por archivo."""
from ..adaptadores.entrada.api import crear_app

app = crear_app()
