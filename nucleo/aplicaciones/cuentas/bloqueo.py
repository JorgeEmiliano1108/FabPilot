"""Bloqueo por intentos fallidos (RF-01 [meta propuesta]: 5 intentos, 15 min; DT-04/56; ADR 0008).

Interfaz pequeña: `segundos_de_bloqueo`, `registrar_fallo`, `registrar_exito`. Mientras una cuenta está bloqueada no se evalúa la
contraseña (ni siquiera la correcta), para que el bloqueo no sirva de oráculo. Los fallos viejos no se acumulan: pasada la ventana
de bloqueo desde el último fallo, el contador empieza de cero. **DT-56:** la fila es por `clave` (correo) **e `ip`** (SHA-256 de la
IP), para que quien conozca un correo no pueda dejarlo fuera desde su IP; el bloqueo nunca se guarda en claro. El número de IPs
bloqueadas de una misma cuenta se vigila y avisa al operador (sin revelar correos ni IPs).
"""
import hashlib
from dataclasses import dataclass
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from nucleo_comun.entorno import leer_int
from nucleo_comun import registro
from nucleo_comun.correo import clave as clave_de_correo, huella

from .models import IntentoDeAcceso

@dataclass(frozen=True)
class Config:
    """Configuración del bloqueo, leída al usarla (DT-78): importar el módulo no depende del entorno."""
    max_fallidos: int
    ventana: timedelta
    ips_para_alertar: int

    @classmethod
    def desde_entorno(cls) -> "Config":
        return cls(
            max_fallidos=leer_int("LOGIN_MAX_FALLIDOS", 5),
            ventana=timedelta(minutes=leer_int("LOGIN_BLOQUEO_MINUTOS", 15)),
            ips_para_alertar=leer_int("LOGIN_BLOQUEO_IPS_ALERTA", 2),
        )


def configuracion() -> Config:
    return Config.desde_entorno()


def _ahora():
    return timezone.now()


def clave_de_ip(ip) -> str:
    """Hash de la IP para la fila: nunca se guarda la IP en claro."""
    return hashlib.sha256(str(ip or "").encode()).hexdigest()


def segundos_de_bloqueo(correo, ip="") -> int:
    """Segundos que faltan para que se levante el bloqueo en esa cuenta+IP; 0 si no está bloqueada."""
    bloqueado_hasta = IntentoDeAcceso.objects.filter(
        clave=clave_de_correo(correo), ip=clave_de_ip(ip)
    ).values_list("bloqueado_hasta", flat=True).first()
    if not bloqueado_hasta:
        return 0
    return max(0, int((bloqueado_hasta - _ahora()).total_seconds()) + 1)


def registrar_fallo(correo, ip="") -> None:
    """Suma un fallo en ese par cuenta+IP. `select_for_update`: dos peticiones simultáneas no cuentan como una."""
    with transaction.atomic():
        fila, _ = IntentoDeAcceso.objects.select_for_update().get_or_create(
            clave=clave_de_correo(correo), ip=clave_de_ip(ip)
        )
        ahora = _ahora()
        cfg = configuracion()
        if fila.ultimo_fallo and ahora - fila.ultimo_fallo > cfg.ventana:
            fila.fallidos, fila.bloqueado_hasta = 0, None
        fila.fallidos += 1
        fila.ultimo_fallo = ahora
        bloqueo_nuevo = fila.fallidos >= cfg.max_fallidos
        if bloqueo_nuevo:
            fila.bloqueado_hasta = ahora + cfg.ventana
        fila.save()                                          # guardar antes de contar: la fila actual también cuenta
        if bloqueo_nuevo:
            registro.evento("cuenta_bloqueada", huella=huella(correo))
            if _ips_bloqueadas(correo, ahora) >= cfg.ips_para_alertar:
                registro.evento("bloqueo_repetido", huella=huella(correo))


def registrar_exito(correo, ip="") -> None:
    """Un acceso correcto reinicia el contador solo de esa cuenta+IP."""
    IntentoDeAcceso.objects.filter(clave=clave_de_correo(correo), ip=clave_de_ip(ip)).update(
        fallidos=0, bloqueado_hasta=None
    )


def _ips_bloqueadas(correo, ahora) -> int:
    """Cuántas IPs distintas tienen bloqueada la cuenta ahora. Solo se cuenta, nunca se registran las IPs."""
    return IntentoDeAcceso.objects.filter(
        clave=clave_de_correo(correo), bloqueado_hasta__gt=ahora
    ).distinct().count()
