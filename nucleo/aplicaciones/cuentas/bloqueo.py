"""Bloqueo por intentos fallidos (RF-01 [meta propuesta]: 5 intentos, 15 min; DT-04; ADR 0008).

Interfaz pequeña: `segundos_de_bloqueo`, `registrar_fallo`, `registrar_exito`. Mientras una cuenta está bloqueada no se evalúa la
contraseña (ni siquiera la correcta), para que el bloqueo no sirva de oráculo. Los fallos viejos no se acumulan: pasada la ventana
de bloqueo desde el último fallo, el contador empieza de cero."""
import hashlib
import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from config.entorno import leer_int

from .models import IntentoDeAcceso

registro = logging.getLogger(__name__)
MAX_FALLIDOS = leer_int("LOGIN_MAX_FALLIDOS", 5)
VENTANA = timedelta(minutes=leer_int("LOGIN_BLOQUEO_MINUTOS", 15))


def _ahora():
    return timezone.now()


def _clave(correo) -> str:
    return hashlib.sha256(str(correo or "").strip().lower()[:254].encode()).hexdigest()


def segundos_de_bloqueo(correo) -> int:
    """Segundos que faltan para que se levante el bloqueo; 0 si la cuenta no está bloqueada."""
    bloqueado_hasta = IntentoDeAcceso.objects.filter(clave=_clave(correo)).values_list("bloqueado_hasta", flat=True).first()
    if not bloqueado_hasta:
        return 0
    return max(0, int((bloqueado_hasta - _ahora()).total_seconds()) + 1)


def registrar_fallo(correo) -> None:
    """Suma un fallo. La fila se bloquea con `select_for_update`: dos peticiones simultáneas no pueden contar como una."""
    with transaction.atomic():
        fila, _ = IntentoDeAcceso.objects.select_for_update().get_or_create(clave=_clave(correo))
        ahora = _ahora()
        if fila.ultimo_fallo and ahora - fila.ultimo_fallo > VENTANA:
            fila.fallidos, fila.bloqueado_hasta = 0, None
        fila.fallidos += 1
        fila.ultimo_fallo = ahora
        if fila.fallidos >= MAX_FALLIDOS:
            fila.bloqueado_hasta = ahora + VENTANA
            registro.warning("Cuenta bloqueada por intentos fallidos (huella %s…)", fila.clave[:12])
        fila.save()


def registrar_exito(correo) -> None:
    IntentoDeAcceso.objects.filter(clave=_clave(correo)).update(fallidos=0, bloqueado_hasta=None)
