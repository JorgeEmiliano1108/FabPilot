"""Modo de una Máquina: Básico (mantenimiento por fecha de compra) o Predictivo (con Lecturas).

ADR 0062. La señal primaria es la última Lectura que C-03 pide a C-06 (DT-86): una Máquina con
sensores es Predictiva desde su primera Lectura, tenga o no una Alerta. La Alerta queda como
respaldo histórico: si C-06 no responde, una Máquina que ya fue evaluada no se degrada a Básica.

Limitación declarada: sin respuesta de C-06 y sin ninguna Alerta, una Máquina con sensores se
muestra como Básica. Es preferible a un interruptor manual que nadie mantiene.
"""
from datetime import datetime

BASICO = "basico"
PREDICTIVO = "predictivo"


def modo_de(ultima_lectura: datetime | None, *, tiene_alerta: bool) -> str:
    """Una sola fuente del Modo para el panel y el Plan. `ultima_lectura` viene de C-06."""
    return PREDICTIVO if ultima_lectura is not None or tiene_alerta else BASICO
