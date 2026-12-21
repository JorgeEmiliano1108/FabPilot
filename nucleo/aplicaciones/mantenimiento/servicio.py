"""Sugerencias de mantenimiento por riesgo y fecha.

La fecha base es la más tardía entre la compra y el fin del último Paro planificado.
El «Nivel de riesgo» se deriva de la última Alerta (puntaje frente a umbral): describe
anomalía, no probabilidad de falla (CONTEXTO.md). Sin fecha base no hay sugerencia.
"""
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.utils import timezone

from aplicaciones.alertas.models import Alerta
from aplicaciones.paros.models import Paro
from nucleo_comun.entorno import leer_int

INTERVALO_POR_DEFECTO = 180
FACTOR_POR_NIVEL = {"alto": 0.5, "medio": 0.75, "bajo": 1}


@dataclass(frozen=True)
class Sugerencia:
    titulo: str
    cuerpo: str
    fecha_sugerida: date


class ServicioDeMantenimiento:
    """Interfaz pequeña: una sugerencia por máquina como máximo."""

    @staticmethod
    def intervalo() -> int:
        """Días entre mantenimientos en Modo Básico. Configurable; 180 es el valor por defecto."""
        return leer_int("INTERVALO_MANTENIMIENTO_DIAS", INTERVALO_POR_DEFECTO)

    def notificacionesPara(self, maquina, ahora=None) -> list[Sugerencia]:
        base = self._fecha_base(maquina)
        if base is None:
            return []

        ultima = self._ultima_alerta(maquina)
        nivel = self._nivel_de_riesgo(maquina)
        intervalo = self.intervalo()
        fecha_sugerida = base + timedelta(days=intervalo * FACTOR_POR_NIVEL[nivel])

        if self._fecha_de(ahora) < fecha_sugerida:
            return []
        # En Modo Básico no hay evaluación de riesgo: afirmar un «nivel bajo» sería inventarlo.
        cuerpo = (
            f"Nivel de riesgo {nivel}. Fecha sugerida: {fecha_sugerida.isoformat()}. "
            "El nivel de riesgo no es una probabilidad de falla."
            if ultima is not None else
            f"Fecha sugerida: {fecha_sugerida.isoformat()}. Mantenimiento por fecha de compra. "
            "Conecta sensores para activar la IA predictiva."
        )
        return [Sugerencia(
            titulo=f"Mantenimiento sugerido para {maquina.nombre}",
            cuerpo=cuerpo,
            fecha_sugerida=fecha_sugerida,
        )]

    @staticmethod
    def _fecha_base(maquina) -> date | None:
        ultimo_paro = (Paro.analizables(maquina.pyme)
                       .filter(maquina=maquina, tipo=Paro.Tipo.PLANIFICADO, fin__isnull=False)
                       .order_by("-fin").first())
        fin = timezone.localdate(ultimo_paro.fin) if ultimo_paro else None
        if fin is None:
            return maquina.fecha_compra
        return max(maquina.fecha_compra, fin) if maquina.fecha_compra else fin

    def _nivel_de_riesgo(self, maquina) -> str:
        ultima = self._ultima_alerta(maquina)
        if ultima is None:
            return "bajo"
        if ultima.puntaje > ultima.umbral:
            return "alto"
        if ultima.puntaje > ultima.umbral * Decimal("0.75"):
            return "medio"
        return "bajo"

    @staticmethod
    def _ultima_alerta(maquina):
        return (Alerta.objects.de(maquina.pyme).filter(maquina=maquina)
                .order_by("-creada_en").first())

    @staticmethod
    def _fecha_de(ahora) -> date:
        if ahora is None:
            return timezone.localdate()
        if isinstance(ahora, datetime):
            return timezone.localdate(ahora) if timezone.is_aware(ahora) else ahora.date()
        return ahora
