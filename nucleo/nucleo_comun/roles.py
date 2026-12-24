"""Roles humanos (Matriz §6.1). ADR 0065 y 0068: en una PYME solo existe el Técnico (R-04); R-05 es el Administrador de la aplicación, fuera de toda PYME.
Los códigos R-01, R-02 y R-03 se retiraron y sus permisos pasaron a R-04 (migraciones cuentas 0003 y 0005)."""
from django.db import models


class Rol(models.TextChoices):
    TECNICO = "R-04", "Técnico"
    ADMINISTRADOR = "R-05", "Administrador de la aplicación"
