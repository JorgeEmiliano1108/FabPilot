"""Corte de las sesiones de una cuenta (DT-135). Cada token lleva la versión con la que se emitió; subirla invalida de
inmediato los de acceso y los de refresco, y además los refrescos vivos quedan en la lista negra."""
from typing import Any

from django.db.models import F
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

CLAVE_DE_VERSION = "ses"


def sesion_vigente(usuario: Any, token: Any) -> bool:
    # Un token emitido antes de DT-135 no trae la versión: vale como 0 y el despliegue no cierra la sesión de nadie.
    return bool(token.get(CLAVE_DE_VERSION, 0) == usuario.version_de_sesion)


def cortar_sesiones(usuario: Any) -> None:
    type(usuario).objects.filter(pk=usuario.pk).update(version_de_sesion=F("version_de_sesion") + 1)
    usuario.refresh_from_db(fields=["version_de_sesion"])
    vivos = OutstandingToken.objects.filter(user=usuario, blacklistedtoken__isnull=True)
    BlacklistedToken.objects.bulk_create([BlacklistedToken(token=t) for t in vivos], ignore_conflicts=True)
