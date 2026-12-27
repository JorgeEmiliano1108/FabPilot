from typing import Any

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models

from nucleo_comun.roles import Rol


class GestorUsuarios(BaseUserManager["Usuario"]):
    use_in_migrations = True

    def create_user(self, email: str, password: str | None, **extra: Any) -> "Usuario":
        usuario = self.model(email=self.normalize_email(email), **extra)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_superuser(self, email: str, password: str | None, **extra: Any) -> "Usuario":
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("rol", Rol.ADMINISTRADOR)
        return self.create_user(email, password, **extra)


class Usuario(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    nombre = models.CharField(max_length=150)
    rol = models.CharField(max_length=4, choices=Rol.choices)
    # R-05 no pertenece a ninguna PYME y no ve datos de negocio (Matriz §6.1).
    pyme = models.ForeignKey("pymes.Pyme", null=True, blank=True, on_delete=models.PROTECT, related_name="usuarios")
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    version_de_sesion = models.PositiveIntegerField(default=0)
    debe_cambiar_clave = models.BooleanField(default=False, db_default=False)  # DT-144: clave temporal sin cambiar

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nombre", "rol"]
    objects = GestorUsuarios()

    class Meta:
        db_table = "cuentas_usuario"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rol="R-05", pyme__isnull=True) | (~models.Q(rol="R-05") & models.Q(pyme__isnull=False)),
                name="usuario_pyme_segun_rol",
            )
        ]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.rol})"


class IntentoDeAcceso(models.Model):
    """Intentos fallidos de acceso por correo y por correo + IP (RF-01, DT-04, DT-56). La clave es el SHA-256 del correo normalizado (o de su clave con la IP): sirve igual para un correo
    que no existe, así la respuesta no revela qué cuentas existen (A07:2025), y la tabla no guarda correos de desconocidos."""

    clave = models.CharField(max_length=64, unique=True)
    fallidos = models.PositiveSmallIntegerField(default=0)
    ultimo_fallo = models.DateTimeField(null=True)
    bloqueado_hasta = models.DateTimeField(null=True)

    class Meta:
        db_table = "cuentas_intento_acceso"
