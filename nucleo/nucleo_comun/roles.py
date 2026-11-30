"""Roles humanos (Matriz §6.1). D-33 / ADR 0021: Administrador (R-01) y Técnico (R-04) en una PYME; R-05 es el operador de la plataforma.
Los códigos R-02 (jefe de mantenimiento) y R-03 (compras) se retiraron: sus permisos pasaron a R-01 (migración cuentas 0003)."""
from django.db import models


class Rol(models.TextChoices):
    ADMIN = "R-01", "Administrador de la PYME"
    TECNICO = "R-04", "Técnico"
    OPERADOR_PLATAFORMA = "R-05", "Vigilante de la aplicación"
