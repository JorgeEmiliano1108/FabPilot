"""Verificación de la Evidencia que C-04 cita en su Diagnóstico (RF-07, LLM09).

Un ID citado no es prueba de nada si no se puede resolver dentro de la PYME y la
Máquina de la Alerta. `L-` pertenece a C-06 y ya fue verificada por T-01 en la
ejecución; las demás referencias se comprueban aquí antes de escribir.
"""
from typing import Any
import re

from aplicaciones.activos.models import Maquina
from aplicaciones.componentes.models import Componente, FichaDeModelo
from aplicaciones.paros.models import Paro

from .models import Evidencia, TipoEvidencia

def detalles_para(diagnostico: Any) -> list[dict[str, Any]]:
    """Foto legible de la Evidencia ya aprobada, en una sola consulta y dentro de su PYME."""
    filas = (Evidencia.objects.de(diagnostico.pyme_id)
             .filter(diagnostico=diagnostico)
             .order_by("pk")
             .values("referencia", "tipo", "resumen", "fecha", "fuente", "pagina"))
    return [dict(fila) for fila in filas]


PREFIJOS = {
    "L": TipoEvidencia.LECTURA,
    "P": TipoEvidencia.PARO,
    "F": TipoEvidencia.FICHA,
    "C": TipoEvidencia.COMPONENTE,
}
REFERENCIA = re.compile(r"([LPFC])-(\d+)")
REFERENCIA_MANUAL = re.compile(r"M-(\d+)#p(\d+)")


def referencias_verificables(pyme_id: int, maquina_id: int, citas: list[dict[str, Any]]) -> bool:
    """Única puerta: rechaza referencias ajenas, inventadas o de otra Máquina."""
    maquina = Maquina.objects.de(pyme_id).filter(pk=maquina_id).first()
    if maquina is None:
        return False
    for cita in citas:
        if REFERENCIA_MANUAL.fullmatch(cita["referencia"]):
            # C-03 entregó el Fragmento filtrado por PYME y `aprobado` (ADR 0044); igual que L-, se confía en T-07.
            if cita["tipo"] != TipoEvidencia.MANUAL:
                return False
            continue
        coincidencia = REFERENCIA.fullmatch(cita["referencia"])
        if coincidencia is None or PREFIJOS[coincidencia[1]] != cita["tipo"]:
            return False
        identificador = int(coincidencia[2])
        if coincidencia[1] == "L":
            continue  # C-06 es el dueño de las lecturas; T-01 las obtuvo en esta ejecución
        if coincidencia[1] == "P":
            if not Paro.analizables(pyme_id).filter(pk=identificador, maquina=maquina).exists():
                return False
        elif coincidencia[1] == "F":
            if not (FichaDeModelo.objects.de(pyme_id).filter(
                pk=identificador, aprobado=True, activo=True,
                marca__iexact=maquina.marca, modelo__iexact=maquina.modelo,
            ).exists()):
                return False
        elif coincidencia[1] == "C":
            if not Componente.objects.de(pyme_id).filter(pk=identificador, aprobado=True, activo=True).exists():
                return False
    return True
