"""Modo de una Máquina: Básico (mantenimiento por fecha de compra) o Predictivo (con Lecturas).

ADR 0062. La señal primaria es la última Lectura que C-03 pide a C-06 (DT-86): una Máquina con
sensores es Predictiva desde su primera Lectura, tenga o no una Alerta. La Alerta queda como
respaldo histórico: si C-06 no responde, una Máquina que ya fue evaluada no se degrada a Básica.

Limitación declarada: sin respuesta de C-06 y sin ninguna Alerta, una Máquina con sensores se
muestra como Básica. Es preferible a un interruptor manual que nadie mantiene.
"""
from typing import Any
from aplicaciones.alertas.models import Alerta

BASICO = "basico"
PREDICTIVO = "predictivo"


def modo_de(maquina: Any, ultima_lectura: Any = None) -> str:
    """Una sola fuente del Modo para el panel y el Plan. `ultima_lectura` viene de C-06."""
    if ultima_lectura is not None:
        return PREDICTIVO
    if Alerta.objects.de(maquina.pyme).filter(maquina=maquina).exists():
        return PREDICTIVO
    return BASICO
