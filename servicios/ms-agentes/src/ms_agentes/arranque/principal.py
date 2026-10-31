"""Inyección de dependencias de C-04."""
import logging

from fastapi import FastAPI
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..adaptadores.entrada.api import crear_router, manejador_de_http, manejador_generico
from ..adaptadores.entrada.seguridad import verificador_de_servicio
from ..adaptadores.salida.clientes_http import ClientePrediccion, ClienteTelemetria, NucleoPendiente
from ..adaptadores.salida.grafo_langgraph import EjecutorLangGraph
from ..adaptadores.salida.modelo_y_trazas import ModeloNoConfigurado, TrazadorEnLog, TrazadorLangSmith
from ..dominio.casos_de_uso import EjecutarDiagnostico
from ..dominio.herramientas import HerramientasDeAlerta
from .config import claves_de_servicio, leer


def construir_ejecutor() -> EjecutarDiagnostico:
    clave = leer("CLAVE_SA_02", obligatorio=True)
    telemetria = ClienteTelemetria(leer("URL_TELEMETRIA", "http://ms-telemetria:8000"), clave)
    prediccion = ClientePrediccion(leer("URL_PREDICCION", "http://ms-prediccion:8000"), clave)
    nucleo = NucleoPendiente()
    if leer("LANGSMITH_API_KEY"):
        from langsmith import Client
        trazador = TrazadorLangSmith(Client(api_key=leer("LANGSMITH_API_KEY")))
    else:
        trazador = TrazadorEnLog()
    return EjecutarDiagnostico(
        EjecutorLangGraph(ModeloNoConfigurado()), trazador,  # el proveedor LLM real se cablea cuando se cierre D-05
        lambda ctx: HerramientasDeAlerta(ctx, telemetria, prediccion, nucleo, nucleo, nucleo),
    )


def crear_app() -> FastAPI:
    logging.basicConfig(level=logging.INFO, format="%(message)s")  # las trazas enmascaradas van a stdout (RNF-06)
    return montar(construir_ejecutor(), claves_de_servicio())


def montar(ejecutar, claves: dict[str, str]) -> FastAPI:
    app = FastAPI(title="C-04 ms-agentes", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.include_router(crear_router(ejecutar, verificador_de_servicio(claves)))
    app.add_exception_handler(StarletteHTTPException, manejador_de_http())
    app.add_exception_handler(Exception, manejador_generico())
    return app
