"""Ayuda de pruebas (DT-79): un mismo doble que cumple los cinco puertos obligatorios de las herramientas."""
from typing import Any

from ms_agentes.dominio.herramientas import PuertosDeHerramientas


def puertos_de(doble: Any, **opcionales: Any) -> PuertosDeHerramientas:
    return PuertosDeHerramientas(lecturas=doble, riesgo=doble, paros=doble, repuestos=doble, borradores=doble, **opcionales)
