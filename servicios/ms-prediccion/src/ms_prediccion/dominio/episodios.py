"""DT-23 / ADR 0014: regla de ALERTA POR EPISODIO (decisión del responsable, 2026-11-22).

Con lotes cada 15 min, una alerta por ciclo generaría unas 96 alertas/día por máquina y una avalancha de
diagnósticos. Un episodio se abre cuando el puntaje **cruza el umbral hacia arriba** y se cierra cuando
baja a él o por debajo. El estado del episodio no se duplica: se deriva del último puntaje guardado.
"""
from .modelos import PuntajeDeRiesgo


def inicia_episodio(anterior: PuntajeDeRiesgo | None, actual: PuntajeDeRiesgo) -> bool:
    """¿Debe crearse una alerta para este puntaje? Solo al abrir un episodio nuevo."""
    if not actual.supera_el_umbral:
        return False
    return anterior is None or not anterior.supera_el_umbral
