"""Modo de una Máquina: Básico (mantenimiento por fecha de compra) o Predictivo (con Lecturas).

ADR 0062. C-03 no tiene llave para leer `lectura` de C-06 (Matriz §9.3), así que la señal
disponible hoy es la existencia de una Alerta: C-05 solo la crea cuando puntuó Lecturas reales.

Limitación declarada: una Máquina con sensores pero sin ninguna Alerta todavía se muestra como
Básica hasta su primera evaluación que supere el umbral. Se corrige cuando C-03 reciba la última
Lectura (rebanada 09, Matriz §9.3).
"""
from aplicaciones.alertas.models import Alerta

BASICO = "basico"
PREDICTIVO = "predictivo"


def modo_de(maquina) -> str:
    """Una sola fuente del Modo para el panel, el Plan y la cola Hoy."""
    if Alerta.objects.de(maquina.pyme).filter(maquina=maquina).exists():
        return PREDICTIVO
    return BASICO
