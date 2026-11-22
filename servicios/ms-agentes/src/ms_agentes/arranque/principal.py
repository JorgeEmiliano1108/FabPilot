"""Inyección de dependencias de C-04."""
from typing import NamedTuple

from fastapi import FastAPI
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..adaptadores.entrada.middleware import Correlacion
from ..adaptadores.observabilidad import configurar_registro
from ..adaptadores.entrada.api import crear_router, manejador_de_http, manejador_generico
from ..adaptadores.entrada.seguridad import verificador_de_servicio
from ..adaptadores.salida import memoria
from ..adaptadores.salida.clientes_http import ClienteNucleo, ClientePrediccion, ClienteTelemetria
from ..adaptadores.salida.grafo_langgraph import EjecutorLangGraph
from ..adaptadores.salida.modelo_y_trazas import ModeloNoConfigurado, TrazadorEnLog, TrazadorLangSmith
from ..dominio.casos_de_uso import EjecutarDiagnostico
from ..dominio.controlador import ControlDeEjecucion
from ..dominio.destinos import verificar_destino_de_trazas
from ..dominio.interruptor import EjecutorDesactivado
from ..dominio.modelo_con_limites import ModeloConLimites
from ..dominio.herramientas import HerramientasDeAlerta
from .config import clave_privada, claves_publicas, exigir_modo_desarrollo, leer


class Adaptadores(NamedTuple):
    lecturas: object      # T-01
    riesgo: object        # T-02
    paros: object         # T-03
    repuestos: object     # T-04
    borradores: object    # T-05
    modelo: object        # E-01
    trazador: object      # E-02


def _sobre_http() -> Adaptadores:
    clave = clave_privada("SA-02")
    nucleo = ClienteNucleo(leer("URL_NUCLEO", "http://django:8000"), clave)
    if leer("LANGSMITH_API_KEY"):
        from langsmith import Client
        # DT-47: validar el endpoint ANTES de construir el cliente (API7:2023, SSRF).
        verificar_destino_de_trazas(leer("LANGSMITH_ENDPOINT", "https://api.langsmith.com"))
        trazador = TrazadorLangSmith(Client(api_key=leer("LANGSMITH_API_KEY")))
    else:
        trazador = TrazadorEnLog()
    return Adaptadores(
        ClienteTelemetria(leer("URL_TELEMETRIA", "http://ms-telemetria:8000"), clave), ClientePrediccion(leer("URL_PREDICCION", "http://ms-prediccion:8000"), clave),
        nucleo, nucleo, nucleo, ModeloNoConfigurado(), trazador,  # el proveedor LLM real se cablea cuando se cierre D-05
    )


def _en_memoria() -> Adaptadores:
    return Adaptadores(memoria.LectorDeLecturasMemoria(), memoria.ConsultorDeRiesgoMemoria(), memoria.LectorDeHistorialParosMemoria(),
                       memoria.BuscadorDeRepuestosMemoria(), memoria.CreadorDeBorradoresMemoria(), memoria.ModeloDeLenguajeMemoria(), memoria.TrazadorMemoria())


# TL-3: agregar otro proveedor (por ejemplo, un LLM real) es agregar un módulo de adaptadores y una entrada aquí; el dominio no cambia.
ADAPTADORES = {"http": _sobre_http, "memoria": _en_memoria}
SOLO_DESARROLLO = {"memoria"}   # DT-29: no arrancan en producción


def crear_adaptadores(clave: str) -> Adaptadores:
    if clave not in ADAPTADORES:
        raise RuntimeError(f"ADAPTADORES={clave!r} no existe; claves válidas: {', '.join(sorted(ADAPTADORES))}.")
    if clave in SOLO_DESARROLLO:
        exigir_modo_desarrollo("ADAPTADORES", clave)
    return ADAPTADORES[clave]()


def construir_ejecutor() -> EjecutarDiagnostico:
    if leer("AGENTES_DESACTIVADOS", "0") == "1":
        return EjecutorDesactivado()               # DT-44: interruptor de emergencia, sin grafo
    a = crear_adaptadores(leer("ADAPTADORES", "http"))  # por defecto, producción; memoria exige MODO=desarrollo (DT-29)
    control = ControlDeEjecucion()
    modelo = ModeloConLimites(a.modelo, control)      # DT-60: presupuesto comprobado ANTES de la llamada
    return EjecutarDiagnostico(
        EjecutorLangGraph(modelo), a.trazador,
        lambda ctx: HerramientasDeAlerta(ctx, a.lecturas, a.riesgo, a.paros, a.repuestos, a.borradores),
    )


def crear_app() -> FastAPI:
    configurar_registro()  # las trazas enmascaradas van a stdout (RNF-06), con request_id y envelope único
    return montar(construir_ejecutor(), claves_publicas())


def montar(ejecutar, claves: dict) -> FastAPI:
    app = FastAPI(title="C-04 ms-agentes", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.include_router(crear_router(ejecutar, verificador_de_servicio(claves)))
    app.add_exception_handler(StarletteHTTPException, manejador_de_http())
    app.add_exception_handler(Exception, manejador_generico())
    app.add_middleware(Correlacion)
    return app
