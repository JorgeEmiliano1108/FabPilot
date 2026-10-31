"""Entidades de C-05 (RF-06). Solo biblioteca estándar y Pydantic (Matriz §2.3)."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MaquinaAEvaluar(BaseModel):
    model_config = ConfigDict(frozen=True)
    pyme_id: int
    maquina_id: int
    umbral: float = Field(ge=0, le=1)  # RF-03: entre 0 y 1


class LecturaResumen(BaseModel):
    id: str  # «L-20481», citable por un diagnóstico (RF-07)
    marca_de_tiempo: datetime
    valores: dict[str, float]


class PuntajeDeRiesgo(BaseModel):
    pyme_id: int
    maquina_id: int
    valor: float = Field(ge=0, le=1)
    umbral: float = Field(ge=0, le=1)
    calculado_en: datetime

    @property
    def supera_el_umbral(self) -> bool:
        return self.valor > self.umbral  # «supera» es estrictamente mayor (RF-06)
