"""Bloqueo por intentos fallidos (RF-01 [meta propuesta]: 5 intentos, 15 min; DT-04, DT-56; ADR 0008).

Interfaz pequeña: `segundos_de_bloqueo`, `registrar_fallo`, `registrar_exito`, siempre con el correo y la IP del cliente.
Dos contadores en la misma tabla, ambos por huella (nunca el correo en claro):
  - cuenta + IP: 5 fallos bloquean a esa IP para esa cuenta. Quien conozca un correo ya no bloquea a la víctima desde otra IP (DT-56).
  - cuenta: 50 fallos desde cualquier IP bloquean la cuenta entera y emiten `cuenta_bloqueada_global` (ataque distribuido).
Mientras una cuenta está bloqueada no se evalúa la contraseña (ni siquiera la correcta), para que el bloqueo no sirva de oráculo.
Los fallos viejos no se acumulan: pasada la ventana desde el último fallo, el contador empieza de cero."""
import hashlib
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from django.conf import settings
from nucleo_comun import registro
from nucleo_comun.correo import clave as clave_de_correo, huella

from .models import IntentoDeAcceso

def _ventana() -> timedelta:
    """La configuración (`settings.LOGIN_*`) se lee al usarla, no al importar el módulo (DT-78)."""
    return timedelta(minutes=settings.LOGIN_BLOQUEO_MINUTOS)


def _clave_par(correo: object, ip: str) -> str:
    """Huella de cuenta + IP: 64 caracteres, como la de la cuenta; ni el correo ni la IP quedan en claro."""
    return hashlib.sha256(f"{clave_de_correo(correo)}|{ip}".encode()).hexdigest()


def _claves(correo: object, ip: str) -> list[str]:
    return [clave_de_correo(correo), _clave_par(correo, ip)]


def segundos_de_bloqueo(correo: object, ip: str) -> int:
    """Segundos que faltan para que se levante el bloqueo (de la cuenta o de esta IP para la cuenta); 0 si no hay."""
    hastas = [h for h in IntentoDeAcceso.objects.filter(clave__in=_claves(correo, ip)).values_list("bloqueado_hasta", flat=True) if h]
    if not hastas:
        return 0
    return max(0, int((max(hastas) - timezone.now()).total_seconds()) + 1)


def _sumar_fallo(clave: str, tope: int, nombre_del_evento: str, correo: object) -> None:
    """La fila se bloquea con `select_for_update`: dos peticiones simultáneas no pueden contar como una."""
    fila, _ = IntentoDeAcceso.objects.select_for_update().get_or_create(clave=clave)
    ahora = timezone.now()
    if fila.ultimo_fallo and ahora - fila.ultimo_fallo > _ventana():
        fila.fallidos, fila.bloqueado_hasta = 0, None
    fila.fallidos = min(fila.fallidos + 1, 32767)  # PositiveSmallIntegerField
    fila.ultimo_fallo = ahora
    if fila.fallidos >= tope and not (fila.bloqueado_hasta and fila.bloqueado_hasta > ahora):
        fila.bloqueado_hasta = ahora + _ventana()
        registro.evento(nombre_del_evento, huella=huella(correo))
    fila.save()


def registrar_fallo(correo: object, ip: str) -> None:
    with transaction.atomic():
        _sumar_fallo(_clave_par(correo, ip), settings.LOGIN_MAX_FALLIDOS, "cuenta_bloqueada", correo)
        _sumar_fallo(clave_de_correo(correo), settings.LOGIN_MAX_FALLIDOS_CUENTA, "cuenta_bloqueada_global", correo)


def registrar_exito(correo: object, ip: str) -> None:
    IntentoDeAcceso.objects.filter(clave__in=_claves(correo, ip)).update(fallidos=0, bloqueado_hasta=None)
