"""S9: perfil de la Máquina y longevidad determinista (RF-07, LLM09).

El Asistente de IA no calcula edad, desgaste, MTBF ni MTTR: este módulo los calcula y devuelve `None`
cuando falta el dato. Así una ficha incompleta nunca se convierte en una cifra inventada.
"""
from datetime import date, datetime
from statistics import mean

from pydantic import BaseModel, ConfigDict, Field

from .modelos import ParoResumen


class Componente(BaseModel):
    """Pieza instalada en una Máquina con su vida útil nominal y su último mantenimiento."""

    model_config = ConfigDict(frozen=True)

    id: int
    nombre: str
    marca: str = ""
    modelo: str = ""
    fecha_instalacion: date | None = None
    horas_al_instalar: float | None = Field(default=None, ge=0)
    vida_util_horas: float | None = Field(default=None, gt=0)
    intervalo_mantenimiento_horas: float | None = Field(default=None, gt=0)


class PerfilDeMaquina(BaseModel):
    """Datos técnicos que el diagnóstico puede usar. El número de serie no se envía al modelo."""

    model_config = ConfigDict(frozen=True)

    id: int
    nombre: str
    tipo: str = ""
    fabricante: str = ""
    modelo: str = ""
    numero_serie: str = ""
    fecha_puesta_en_marcha: date | None = None
    horas_de_operacion: float | None = Field(default=None, ge=0)
    componentes: list[Componente] = Field(default_factory=list)


class LongevidadDeComponente(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    nombre: str
    horas_desde_instalacion: float | None = None
    vida_restante_horas: float | None = None
    desgaste: float | None = None
    agotado: bool | None = None
    horas_para_mantenimiento: float | None = None


class Longevidad(BaseModel):
    model_config = ConfigDict(frozen=True)

    horas: float | None = None
    edad_dias: int | None = None
    mtbf_horas: float | None = None
    mttr_horas: float | None = None
    fuente_de_horas: str = "desconocido"
    componentes: list[LongevidadDeComponente] = Field(default_factory=list)


def _longevidad_de_componente(componente: Componente, horas: float | None) -> LongevidadDeComponente:
    if horas is None or componente.horas_al_instalar is None:
        return LongevidadDeComponente(id=componente.id, nombre=componente.nombre)
    desde = max(0.0, horas - componente.horas_al_instalar)
    restante = desgaste = agotado = mantenimiento = None
    if componente.vida_util_horas is not None:
        restante = max(0.0, componente.vida_util_horas - desde)
        desgaste = desde / componente.vida_util_horas
        agotado = desgaste >= 1
    if componente.intervalo_mantenimiento_horas is not None:
        mantenimiento = componente.intervalo_mantenimiento_horas - (desde % componente.intervalo_mantenimiento_horas)
    return LongevidadDeComponente(
        id=componente.id, nombre=componente.nombre, horas_desde_instalacion=desde,
        vida_restante_horas=restante, desgaste=desgaste, agotado=agotado,
        horas_para_mantenimiento=mantenimiento,
    )


def calcular_longevidad(perfil: PerfilDeMaquina, paros: list[ParoResumen], ahora: datetime) -> Longevidad:
    """Calcula solo lo que los datos permiten; no imputa horas ni fechas ausentes."""
    horas = perfil.horas_de_operacion
    edad = None
    if perfil.fecha_puesta_en_marcha is not None:
        edad = max(0, (ahora.date() - perfil.fecha_puesta_en_marcha).days)

    no_planificados = [p for p in paros if p.tipo == "no_planificado"]
    mtbf = horas / len(no_planificados) if horas is not None and no_planificados else None
    cerrados = [p for p in no_planificados if p.fin is not None]
    mttr = mean((p.fin - p.inicio).total_seconds() / 3600 for p in cerrados) if cerrados else None

    return Longevidad(
        horas=horas, edad_dias=edad, mtbf_horas=mtbf, mttr_horas=mttr,
        fuente_de_horas="contador" if horas is not None else "desconocido",
        componentes=[_longevidad_de_componente(c, horas) for c in perfil.componentes],
    )
