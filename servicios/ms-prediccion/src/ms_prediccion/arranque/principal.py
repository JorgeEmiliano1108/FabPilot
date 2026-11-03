"""Inyección de dependencias de C-05."""
from fastapi import FastAPI
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..adaptadores.entrada.api import crear_router, manejador_de_http, manejador_generico
from ..adaptadores.entrada.seguridad import verificador_de_servicio
from ..adaptadores.salida import memoria
from ..adaptadores.salida.clientes_http import ClienteAlertasNucleo, ClienteTelemetria
from ..adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria, ModeloPlaceholder
from ..dominio.casos_de_uso import ConsultarRiesgo, EvaluarMaquina
from .config import claves_de_servicio, leer


def _sobre_http():
    clave = leer("CLAVE_SA_03", obligatorio=True)
    return (ClienteTelemetria(leer("URL_TELEMETRIA", "http://ms-telemetria:8000"), clave), ModeloPlaceholder(),
            ClienteAlertasNucleo(leer("URL_NUCLEO", "http://django:8000"), clave), AlmacenEnMemoria())


def _en_memoria():
    return memoria.ProveedorDeLecturasMemoria(), ModeloPlaceholder(), memoria.PublicadorDeAlertasMemoria(), AlmacenEnMemoria()


# TL-3: agregar otro proveedor es agregar un módulo de adaptadores y una entrada aquí; el dominio no cambia.
ADAPTADORES = {"http": _sobre_http, "memoria": _en_memoria}


def crear_adaptadores(clave: str):
    """Devuelve (lecturas, modelo, alertas, almacén) para la clave dada."""
    if clave not in ADAPTADORES:
        raise RuntimeError(f"ADAPTADORES={clave!r} no existe; claves válidas: {', '.join(sorted(ADAPTADORES))}.")
    return ADAPTADORES[clave]()


def construir_casos_de_uso():
    clave = leer("ADAPTADORES", "http")  # [Supuesto] nombre de la variable; el valor por defecto conserva el comportamiento actual
    lecturas, modelo, alertas, almacen = crear_adaptadores(clave)
    return EvaluarMaquina(lecturas, modelo, alertas, almacen), ConsultarRiesgo(almacen)


def crear_app() -> FastAPI:
    _evaluar, consultar = construir_casos_de_uso()  # `_evaluar` lo usará el planificador (brecha HU-05)
    return montar(consultar, claves_de_servicio())


def montar(consultar_riesgo, claves: dict[str, str]) -> FastAPI:
    app = FastAPI(title="C-05 ms-predicción", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.include_router(crear_router(consultar_riesgo, verificador_de_servicio(claves)))
    app.add_exception_handler(StarletteHTTPException, manejador_de_http())
    app.add_exception_handler(Exception, manejador_generico())
    return app
