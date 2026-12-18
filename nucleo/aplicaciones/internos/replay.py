"""Consumo de `jti` de los tokens de servicio (DT-97). `consumir(jti, exp)` dice si es la primera vez; `depurar()` borra los caducados.

`consumir` corre con svc_django y solo inserta: el rol de la aplicación no tiene DELETE (PL-08/09). `depurar` la llama el comando
`depurar_jti` desde `infra/scripts/limpiar-tokens.sh`, con el rol de migraciones, igual que `flushexpiredtokens`."""
from datetime import datetime, timezone as tz

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import JtiConsumido

MAX_JTI = 64


def consumir(jti, exp: int) -> bool:
    """True si el `jti` no se había visto; False si es un reenvío o no es un `jti` válido."""
    if not isinstance(jti, str) or not 0 < len(jti) <= MAX_JTI:
        return False
    try:
        with transaction.atomic():  # punto de guardado: un IntegrityError no rompe la transacción de la petición
            JtiConsumido.objects.create(jti=jti, caduca=datetime.fromtimestamp(exp, tz=tz.utc))
    except IntegrityError:
        return False
    return True


def depurar() -> int:
    """Borra los `jti` cuyo token ya venció: un token vencido se rechaza por `exp`, así que recordarlo no protege nada."""
    borrados, _ = JtiConsumido.objects.filter(caduca__lt=timezone.now()).delete()
    return borrados
