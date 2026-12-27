"""El aviso de mantenimiento de una Máquina; la fecha sale de `estimacion.py` (ADR 0069)."""
from dataclasses import dataclass
from datetime import date, datetime

from django.utils import timezone

from .estimacion import Estimacion, estimar

@dataclass(frozen=True)
class Sugerencia:
    titulo: str
    cuerpo: str
    fecha_sugerida: date


def fecha_de(ahora) -> date:
    if ahora is None:
        return timezone.localdate()
    if isinstance(ahora, datetime):
        return timezone.localdate(ahora) if timezone.is_aware(ahora) else ahora.date()
    return ahora


class ServicioDeMantenimiento:
    """Interfaz pequeña: una sugerencia por máquina como máximo."""

    def notificacionesPara(self, maquina, ahora=None) -> list[Sugerencia]:
        hoy = fecha_de(ahora)
        estimacion, = estimar(maquina.pyme, maquinas=[maquina], hoy=hoy)
        return self.sugerencia(estimacion, hoy)

    @staticmethod
    def sugerencia(estimacion: Estimacion, hoy: date) -> list[Sugerencia]:
        maquina, prediccion = estimacion.maquina, estimacion.prediccion
        if prediccion.fecha is None or hoy < prediccion.fecha:
            return []
        origen = {"fallas": "Según el tiempo entre sus fallas registradas.",
                  "ficha": "Según su Manual aprobado.",
                  "intervalo_por_defecto": "Mantenimiento por fecha de compra."}[prediccion.base]
        costo = f" Un paro costaría cerca de ${prediccion.costo_estimado:,.2f} MXN." if prediccion.costo_estimado else ""
        return [Sugerencia(
            titulo=f"Mantenimiento sugerido para {maquina.nombre}",
            cuerpo=f"Fecha sugerida: {prediccion.fecha.isoformat()}. {origen}{costo}",
            fecha_sugerida=prediccion.fecha,
        )]
