"""Entidades de C-05 (RF-06). Solo biblioteca estándar y Pydantic (Matriz §2.3)."""
from datetime import datetime
from typing import Literal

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
    sin_evidencia: bool = False  # RF-06: sin lecturas no se inventa riesgo ni se crea Alerta
    alerta_creada_id: int | None = None  # ID que devuelve C-03; None si no se creó o no se pudo crear

    @property
    def supera_el_umbral(self) -> bool:
        return self.valor > self.umbral  # «supera» es estrictamente mayor (RF-06)


class ResultadoDeRiesgo(BaseModel):
    """Salida del lote (ADR 0014): un riesgo por máquina, con su nivel y lo que disparó aguas abajo."""

    id: str  # identificador estable del riesgo en esta ventana, para poder citarlo en el sembrador
    pyme_id: int
    maquina_id: int
    puntaje: float = Field(ge=0, le=1)
    umbral: float = Field(ge=0, le=1)
    nivel: Literal["bajo", "medio", "alto"]
    sin_evidencia: bool = False
    alerta_creada_id: int | None = None
    diagnostico_id: str | None = None  # traza devuelta por C-04; None si no se pudo pedir
