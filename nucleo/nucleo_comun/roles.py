"""Roles humanos R-01 a R-05 (Matriz §3 y §6.1)."""
from django.db import models


class Rol(models.TextChoices):
    ADMIN = "R-01", "Administrador de la PYME"
    JEFE_MANTENIMIENTO = "R-02", "Jefe de mantenimiento"
    COMPRAS = "R-03", "Compras"
    TECNICO = "R-04", "Técnico"
    OPERADOR_PLATAFORMA = "R-05", "Operador de plataforma"
