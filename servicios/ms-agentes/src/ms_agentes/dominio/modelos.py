"""Entidades de C-04. Solo biblioteca estándar y Pydantic (Matriz §2.3)."""
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ContextoDeAlerta(BaseModel):
    """La PYME, la máquina y la alerta los fija el servidor, nunca el modelo (Matriz §6)."""
    model_config = ConfigDict(frozen=True)
    pyme_id: int
    maquina_id: int
    alerta_id: int


class EstadoDiagnostico(StrEnum):
    COMPLETO = "completo"
    INCOMPLETO = "incompleto"  # RNF-07: se llegó a un tope
    SIN_EVIDENCIA_SUFICIENTE = "sin_evidencia_suficiente"  # resultado válido, no un error (RF-07)


class LecturaResumen(BaseModel):
    id: str
    marca_de_tiempo: datetime
    valores: dict[str, float]


class ParoResumen(BaseModel):
    id: str  # «P-318»
    inicio: datetime
    fin: datetime | None
    tipo: str
    causa: str


class Riesgo(BaseModel):
    valor: float = Field(ge=0, le=1)
    umbral: float = Field(ge=0, le=1)


class Repuesto(BaseModel):
    id: int
    nombre: str
    precio: float = Field(ge=0)


class PropuestaDeDiagnostico(BaseModel):
    """Salida no confiable del modelo: el dominio la valida antes de usarla (LLM05, LLM09).

    `sin_evidencia_suficiente` es un resultado válido (RF-07), también cuando existen datos pero no bastan
    para explicar la alerta. En ese caso la causa y las citas se omiten y no se crea Borrador.
    """

    causa_probable: str = Field(default="", max_length=300)
    ids_citados: list[str] = Field(default_factory=list)
    sin_evidencia_suficiente: bool = False

    @model_validator(mode="after")
    def _propuesta_coherente(self):
        if self.sin_evidencia_suficiente:
            return self
        if not self.causa_probable.strip():
            raise ValueError("se exige una causa probable o declarar sin evidencia suficiente")
        if not self.ids_citados:
            raise ValueError("sin evidencia suficiente debe declararse explícitamente")
        return self


class PropuestaDeRepuesto(BaseModel):
    repuesto_id: int
    cantidad: int = Field(ge=1)


class Diagnostico(BaseModel):
    estado: EstadoDiagnostico
    causa_probable: str | None = None
    evidencia: list[str] = []


class ResultadoDeEjecucion(BaseModel):
    diagnostico: Diagnostico
    borrador_id: str | None = None
    pasos: int
    traza_id: str
    motivo_de_corte: str | None = None
    borrador_omitido_por_limite: bool = False  # RF-08: monto sobre el límite → sin borrador y se avisa
