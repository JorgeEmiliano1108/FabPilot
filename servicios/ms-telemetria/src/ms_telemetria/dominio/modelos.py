"""Entidades y validación de lecturas (RF-04). Solo biblioteca estándar y Pydantic (Matriz §2.3)."""
import math
from datetime import datetime, timedelta, timezone
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

IdDispositivo = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
NombreValor = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,39}$")]

MAX_VALORES = 32  # [Supuesto] el esquema de condición no está definido en las fuentes
FUTURO_TOLERADO = timedelta(minutes=5)  # [Supuesto] mismo orden que la tolerancia de reloj de RF-13


class LecturaEntrante(BaseModel):
    """Lo que envía un dispositivo. Todo lo que no cumpla se rechaza con 422 (RF-04)."""

    model_config = ConfigDict(extra="forbid")

    dispositivo_id: IdDispositivo
    marca_de_tiempo: datetime
    valores: dict[NombreValor, float] = Field(min_length=1, max_length=MAX_VALORES)

    @field_validator("marca_de_tiempo")
    @classmethod
    def _con_zona_y_no_futura(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("La marca de tiempo debe incluir zona horaria.")
        if v > datetime.now(timezone.utc) + FUTURO_TOLERADO:
            raise ValueError("La marca de tiempo está en el futuro.")
        return v

    @field_validator("valores")
    @classmethod
    def _finitos(cls, v: dict[str, float]) -> dict[str, float]:
        if not all(math.isfinite(x) for x in v.values()):
            raise ValueError("Los valores deben ser números finitos.")
        return v


class Dispositivo(BaseModel):
    id: str
    pyme_id: int
    maquina_id: int


class Lectura(BaseModel):
    id: int
    dispositivo_id: str
    pyme_id: int
    maquina_id: int
    marca_de_tiempo: datetime
    valores: dict[str, float]

    @property
    def etiqueta(self) -> str:
        """ID citable por un diagnóstico (RF-07), p. ej. «L-20481»."""
        return f"L-{self.id}"


class MotivoDeRechazo(BaseModel):
    motivo: str
    conteo: int


class CalidadDeMaquina(BaseModel):
    """ND-03: qué pasó con las Lecturas de una Máquina en una ventana.

    `aceptadas` sale de `lectura` y `rechazadas` del agregado de 422; los motivos van ordenados
    de más a menos frecuente. No lleva umbral ni semáforo: es una cifra, no una decisión.
    """

    maquina_id: int
    aceptadas: int
    rechazadas: int
    motivos: list[MotivoDeRechazo]

    @property
    def porcentaje_rechazo(self) -> float:
        total = self.aceptadas + self.rechazadas
        return self.rechazadas / total if total else 0.0
