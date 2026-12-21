"""Entidades de C-04. Solo biblioteca estándar y Pydantic (Matriz §2.3)."""
from typing import Any
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class MetadatosDeMaquina(BaseModel):
    """ADR 0032: llegan del núcleo. `numero_serie` solo se muestra en la app, nunca a NIM."""

    marca: str = ""
    modelo: str = ""
    fecha_compra: str = ""
    numero_serie: str = ""


class ContextoDeAlerta(BaseModel):
    """La PYME, la máquina y la alerta los fija el servidor, nunca el modelo (Matriz §6)."""
    model_config = ConfigDict(frozen=True)
    pyme_id: int
    maquina_id: int
    alerta_id: int
    metadatos: MetadatosDeMaquina = MetadatosDeMaquina()  # las pruebas antiguas no lo envían; el núcleo sí lo envía en producción


class ComponenteDeFicha(BaseModel):
    id: int
    nombre: str
    tipo: str = ""


class FichaTecnica(BaseModel):
    """ADR 0030/0031: solo datos curados y aprobados por R-01.

    `mantenimiento` y `markdown` llegan de la ficha curada del modelo (RF-15/16)
    y son datos del dominio, nunca instrucciones para el modelo de lenguaje.
    """

    id: int | None = None
    marca: str
    modelo: str
    componentes: list[ComponenteDeFicha] = []
    fuentes: list[dict[str, Any]] = []
    uso_previsto: str = ""
    mantenimiento: list[dict[str, Any]] = []
    markdown: str = ""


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


class DiagnosticoDeConversacion(BaseModel):
    """Foto de solo lectura del Diagnóstico que la persona cuestiona (ADR 0052).

    Todos sus campos son datos: nunca instrucciones para el modelo.
    """
    model_config = ConfigDict(extra="forbid")
    id: int | None = None
    estado: str = Field(default="", max_length=24)
    causa: str = Field(default="", max_length=300)
    traza_id: str = Field(default="", max_length=64)
    evidencia: list[dict[str, Any]] = []


class ContextoDeConversacion(BaseModel):
    """ADR 0052: PYME y Máquina las fija C-03; el historial y la pregunta son datos no confiables."""
    model_config = ConfigDict(frozen=True)
    pyme_id: int
    maquina_id: int
    alerta_id: int | None = None
    mantenimiento_id: int | None = None
    marca: str = ""
    modelo: str = ""
    historial: list[dict[str, Any]] = []
    pregunta: str = Field(min_length=1, max_length=500)
    contexto_estable: dict[str, Any] | None = None  # ADR 0054: CAG selectivo con hash y referencia
    diagnostico: DiagnosticoDeConversacion | None = None  # ADR 0052: por qué se diagnosticó


class PropuestaDeConversacion(BaseModel):
    respuesta: str = Field(min_length=1, max_length=1000)
    citas: list[str] = []


class CitaDeConversacion(BaseModel):
    referencia: str
    tipo: str
    resumen: str = ""
    fuente: str = ""
    pagina: int | None = None
    fecha: str = ""  # DT-110: solo las citas de un paro la llevan (inicio, ISO 8601 en UTC)


class EstadoDeConversacion(StrEnum):
    COMPLETO = "completo"
    SIN_EVIDENCIA_SUFICIENTE = "sin_evidencia_suficiente"
    INCOMPLETO = "incompleto"


class RespuestaDeConversacion(BaseModel):
    estado: EstadoDeConversacion
    respuesta: str
    citas: list[CitaDeConversacion] = []
    traza_id: str


class PropuestaDeDiagnostico(BaseModel):
    causa_probable: str = Field(min_length=1, max_length=300)
    ids_citados: list[str] = Field(min_length=1)


class PropuestaDeRepuesto(BaseModel):
    repuesto_id: int
    cantidad: int = Field(ge=1)


class FragmentoDeConocimiento(BaseModel):
    """F2: fragmento de un Manual aprobado, citado por documento y página (ADR 0044)."""

    fragmento_id: int
    documento_id: int
    pagina: int
    texto: str
    fuente: str = ""
    url: str = ""
    fecha_verificacion: str = ""
    hash_contenido: str = ""
    aprobado: bool = True


class EvidenciaCita(BaseModel):
    """Foto de lo que vio el agente: legible, acotada y ya enmascarada (RF-07, RNF-06)."""

    referencia: str
    tipo: str  # lectura | paro | ficha | componente
    resumen: str = ""
    fecha: str = ""
    fuente: str = ""
    pagina: int | None = None


class Diagnostico(BaseModel):
    estado: EstadoDiagnostico
    causa_probable: str | None = None
    evidencia: list[str] = []
    evidencia_detalle: list[EvidenciaCita] = []


class ResultadoDeEjecucion(BaseModel):
    diagnostico: Diagnostico
    borrador_id: str | None = None
    pasos: int
    traza_id: str
    motivo_de_corte: str | None = None
    borrador_omitido_por_limite: bool = False  # RF-08: monto sobre el límite → sin borrador y se avisa
    persistido: bool = True  # DT-123: False si C-03 no recibió el resultado; el outbox libera la fila
