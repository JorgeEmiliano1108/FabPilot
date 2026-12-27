"""Licencia de una PYME (DT-143, RF-36): cuántas Máquinas puede tener y hasta cuándo puede dar de alta.

Solo frena altas nuevas. Lo ya registrado se sigue consultando y los Paros nunca se bloquean.
"""
from typing import Any

from django.utils import timezone

from aplicaciones.activos.models import Maquina
from nucleo_comun.errores import Conflicto

from .models import Pyme


class LicenciaAgotada(Conflicto):
    default_code = "licencia_agotada"


def exigir_cupo(pyme: Pyme) -> None:
    """Debe llamarse dentro de la transacción que crea la Máquina: bloquea la PYME hasta que termine,
    para que dos altas simultáneas no cuenten lo mismo."""
    actual: Any = Pyme.objects.select_for_update().get(pk=pyme.pk)
    if actual.licencia_vence and actual.licencia_vence < timezone.localdate():
        raise LicenciaAgotada(f"Tu licencia venció el {actual.licencia_vence.isoformat()}. "
                              "Puedes seguir registrando paros; para dar de alta máquinas, pide renovarla.")
    if Maquina.objects.de(actual).count() >= actual.limite_maquinas:
        raise LicenciaAgotada(f"Tu licencia permite {actual.limite_maquinas} máquinas y ya las usas. "
                              "Pide ampliarla para registrar otra.")
