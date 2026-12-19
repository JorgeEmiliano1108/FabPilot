"""Raíz de composición de C-04 (TL-3): los adaptadores ocupan los puertos solo aquí, y mypy estricto lo comprueba.

DT-79: `Adaptadores` tipaba sus campos como `object` y eso ocultó que `ClienteNucleo` no cumplía
`RegistroDeDiagnosticos` (sin `guardar`). Con los `Protocol` como tipos, un adaptador que no cumple su puerto no compila.
"""
from collections.abc import Callable
from typing import Any, NamedTuple

from ..adaptadores.salida import memoria
from ..adaptadores.salida.catalogo_semilla import BuscadorCatalogoSemilla
from ..adaptadores.salida.clientes_http import ClienteConocimiento, ClienteNucleo, ClientePrediccion, ClienteTelemetria
from ..adaptadores.salida.grafo_langgraph import EjecutorLangGraph
from ..adaptadores.salida.modelo_nim import ModeloNim
from ..adaptadores.salida.modelo_y_trazas import TrazadorEnLog, TrazadorLangSmith
from ..dominio.casos_de_uso import EjecutarDiagnostico
from ..dominio.conversacion import ResponderConversacion
from ..dominio.herramientas import HerramientasDeAlerta, PuertosDeHerramientas
from ..dominio.modelos import ContextoDeAlerta, MetadatosDeMaquina
from ..puertos.salida import (BuscadorDeConocimiento, BuscadorDeFichas, BuscadorDeRepuestos, ConsultorDeRiesgo,
                              CreadorDeBorradores, LectorDeHistorialParos, LectorDeLecturas, ModeloDeAgentes,
                              RegistroDeDiagnosticos, Trazador)
from .config import clave_privada, exigir_modo_desarrollo, leer


class Adaptadores(NamedTuple):
    lecturas: LectorDeLecturas              # T-01
    riesgo: ConsultorDeRiesgo               # T-02
    paros: LectorDeHistorialParos           # T-03
    repuestos: BuscadorDeRepuestos          # T-04
    borradores: CreadorDeBorradores         # T-05
    modelo: ModeloDeAgentes                 # E-01
    trazador: Trazador                      # E-02
    fichas: BuscadorDeFichas | None         # T-06 (ADR 0030)
    conocimiento: BuscadorDeConocimiento    # T-07 (ADR 0044)
    nombres: Callable[[int], frozenset[str]]  # RNF-06: nombres de la PYME para enmascarar
    registro: RegistroDeDiagnosticos        # persistencia del Diagnóstico en C-03 con SA-02


def _sobre_http() -> Adaptadores:
    clave = clave_privada("SA-02")
    nucleo = ClienteNucleo(leer("URL_NUCLEO", "http://django:8000"), clave)
    trazador: Trazador = TrazadorEnLog()
    if clave_langsmith := leer("LANGSMITH_API_KEY"):
        from langsmith import Client
        trazador = TrazadorLangSmith(Client(api_key=clave_langsmith))
    return Adaptadores(
        ClienteTelemetria(leer("URL_TELEMETRIA", "http://ms-telemetria:8000"), clave),
        ClientePrediccion(leer("URL_PREDICCION", "http://ms-prediccion:8000"), clave),
        nucleo, nucleo, nucleo,
        ModeloNim(api_key=leer("NIM_API_KEY", obligatorio=True)),
        trazador,
        BuscadorCatalogoSemilla(nucleo),
        ClienteConocimiento(leer("URL_CONOCIMIENTO", "http://ms-conocimiento:8000"), clave),
        nucleo.nombres,
        nucleo,
    )


def _en_memoria() -> Adaptadores:
    return Adaptadores(memoria.LectorDeLecturasMemoria(), memoria.ConsultorDeRiesgoMemoria(), memoria.LectorDeHistorialParosMemoria(),
                       memoria.BuscadorDeRepuestosMemoria(), memoria.CreadorDeBorradoresMemoria(), memoria.ModeloDeLenguajeMemoria(),
                       memoria.TrazadorMemoria(), None, memoria.BuscadorDeConocimientoMemoria(), memoria.ProveedorDeNombresMemoria(),
                       memoria.RegistroDeDiagnosticosMemoria())


ADAPTADORES: dict[str, Callable[[], Adaptadores]] = {"http": _sobre_http, "memoria": _en_memoria}
SOLO_DESARROLLO = {"memoria"}  # DT-29: no arrancan en producción


def crear_adaptadores(clave: str) -> Adaptadores:
    if clave not in ADAPTADORES:
        raise RuntimeError(f"ADAPTADORES={clave!r} no existe; claves válidas: {', '.join(sorted(ADAPTADORES))}.")
    if clave in SOLO_DESARROLLO:
        exigir_modo_desarrollo("ADAPTADORES", clave)
    return ADAPTADORES[clave]()


def adaptadores_configurados() -> Adaptadores:
    """Un solo juego de adaptadores por proceso: el ejecutor y la Conversación comparten clientes HTTP."""
    return crear_adaptadores(leer("ADAPTADORES", "http"))


def _puertos(a: Adaptadores) -> PuertosDeHerramientas:
    return PuertosDeHerramientas(a.lecturas, a.riesgo, a.paros, a.repuestos, a.borradores,
                                 fichas=a.fichas, conocimiento=a.conocimiento)


def construir_ejecutor(a: Adaptadores) -> EjecutarDiagnostico:
    return EjecutarDiagnostico(
        EjecutorLangGraph(a.modelo, a.nombres), a.trazador, _puertos(a).para,
        registro=a.registro, nombres_a_enmascarar=a.nombres,
    )


def construir_responder(a: Adaptadores) -> ResponderConversacion:
    """Solo herramientas de lectura: la Conversación nunca ve T-04 ni T-05 (ADR 0052)."""
    puertos = _puertos(a)

    def herramientas(pyme_id: int, maquina_id: int, marca: str = "", modelo: str = "") -> HerramientasDeAlerta:
        return puertos.para(ContextoDeAlerta(pyme_id=pyme_id, maquina_id=maquina_id, alerta_id=0,
                                             metadatos=MetadatosDeMaquina(marca=marca, modelo=modelo)))

    def ficha(marca: str, modelo: str, p: int) -> Any:
        return herramientas(p, 0, marca, modelo).t06_consultar_ficha("AG-05") if marca and modelo else None

    def conocimiento(p: int, marca: str, modelo: str, consulta: str) -> Any:
        return herramientas(p, 0, marca, modelo).t07_buscar_conocimiento("AG-05") if marca and modelo else []

    return ResponderConversacion(
        lecturas=lambda p, m: herramientas(p, m).t01_leer_lecturas("AG-02"),
        riesgo=lambda p, m: herramientas(p, m).t02_consultar_riesgo("AG-03"),
        paros=lambda p, m: herramientas(p, m).t03_leer_historial_paros("AG-03"),
        ficha=ficha, conocimiento=conocimiento,
        modelo=a.modelo, trazador=a.trazador, nombres_a_enmascarar=a.nombres,
    )
