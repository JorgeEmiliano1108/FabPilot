"""Inyección de dependencias de C-05."""
from fastapi import FastAPI
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..adaptadores.entrada.api import crear_router, manejador_de_http, manejador_generico
from ..adaptadores.entrada.seguridad import verificador_de_servicio
from ..adaptadores.salida.clientes_http import ClienteAlertasNucleo, ClienteTelemetria
from ..adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria, ModeloPlaceholder
from ..dominio.casos_de_uso import ConsultarRiesgo, EvaluarMaquina
from .config import claves_de_servicio, leer


def construir_casos_de_uso():
    clave = leer("CLAVE_SA_03", obligatorio=True)
    almacen = AlmacenEnMemoria()
    evaluar = EvaluarMaquina(ClienteTelemetria(leer("URL_TELEMETRIA", "http://ms-telemetria:8000"), clave), ModeloPlaceholder(),
                             ClienteAlertasNucleo(leer("URL_NUCLEO", "http://django:8000"), clave), almacen)
    return evaluar, ConsultarRiesgo(almacen)


def crear_app() -> FastAPI:
    _evaluar, consultar = construir_casos_de_uso()  # `_evaluar` lo usará el planificador (brecha HU-05)
    return montar(consultar, claves_de_servicio())


def montar(consultar_riesgo, claves: dict[str, str]) -> FastAPI:
    app = FastAPI(title="C-05 ms-predicción", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.include_router(crear_router(consultar_riesgo, verificador_de_servicio(claves)))
    app.add_exception_handler(StarletteHTTPException, manejador_de_http())
    app.add_exception_handler(Exception, manejador_generico())
    return app
