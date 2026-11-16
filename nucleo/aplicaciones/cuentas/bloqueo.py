"""Bloqueo por intentos fallidos (RF-01 [meta propuesta]: 5 intentos, 15 min; DT-04; ADR 0008).

Interfaz pequeña: `segundos_de_bloqueo`, `registrar_fallo`, `registrar_exito`. Mientras una cuenta está bloqueada no se evalúa la
contraseña (ni siquiera la correcta), para que el bloqueo no sirva de oráculo. Los fallos viejos no se acumulan: pasada la ventana
de bloqueo desde el último fallo, el contador empieza de cero."""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from nucleo_comun.entorno import leer_int
from nucleo_comun import registro
from nucleo_comun.correo import clave as clave_de_correo, huella

from .models import IntentoDeAcceso

MAX_FALLIDOS = leer_int("LOGIN_MAX_FALLIDOS", 5)
VENTANA = timedelta(minutes=leer_int("LOGIN_BLOQUEO_MINUTOS", 15))


def _ahora():
    return timezone.now()


def segundos_de_bloqueo(correo) -> int:
    """Segundos que faltan para que se levante el bloqueo; 0 si la cuenta no está bloqueada."""
    bloqueado_hasta = IntentoDeAcceso.objects.filter(clave=clave_de_correo(correo)).values_list("bloqueado_hasta", flat=True).first()
    if not bloqueado_hasta:
        return 0
    return max(0, int((bloqueado_hasta - _ahora()).total_seconds()) + 1)


def registrar_fallo(correo) -> None:
    """Suma un fallo. La fila se bloquea con `select_for_update`: dos peticiones simultáneas no pueden contar como una."""
    with transaction.atomic():
        fila, _ = IntentoDeAcceso.objects.select_for_update().get_or_create(clave=clave_de_correo(correo))
        ahora = _ahora()
        if fila.ultimo_fallo and ahora - fila.ultimo_fallo > VENTANA:
            fila.fallidos, fila.bloqueado_hasta = 0, None
        fila.fallidos += 1
        fila.ultimo_fallo = ahora
        if fila.fallidos >= MAX_FALLIDOS:
            fila.bloqueado_hasta = ahora + VENTANA
            registro.evento("cuenta_bloqueada", huella=huella(correo))
        fila.save()


def registrar_exito(correo) -> None:
    IntentoDeAcceso.objects.filter(clave=clave_de_correo(correo)).update(fallidos=0, bloqueado_hasta=None)
