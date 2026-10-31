"""Inyección de dependencias: único lugar donde se unen dominio y adaptadores (Matriz §2.3)."""
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy import create_engine

from ..adaptadores.entrada.api import crear_router, manejador_de_http, manejador_de_validacion, manejador_generico
from ..adaptadores.entrada.seguridad import verificador_de_servicio
from ..adaptadores.salida.repositorios import RegistroDeRechazosSQL, RepositorioDispositivosSQL, RepositorioLecturasSQL
from ..dominio.casos_de_uso import ConsultarLecturas, RecibirLectura, RegistrarRechazoDeEsquema
from .config import claves_de_servicio, url_base_de_datos


def crear_app(motor=None, claves: dict[str, str] | None = None) -> FastAPI:
    motor = motor or create_engine(url_base_de_datos(), pool_pre_ping=True)
    dispositivos, lecturas, rechazos = RepositorioDispositivosSQL(motor), RepositorioLecturasSQL(motor), RegistroDeRechazosSQL(motor)
    return montar(
        RecibirLectura(dispositivos, lecturas, rechazos), ConsultarLecturas(lecturas),
        RegistrarRechazoDeEsquema(dispositivos, rechazos), claves if claves is not None else claves_de_servicio(),
    )


def montar(recibir, consultar, registrar_rechazo, claves: dict[str, str]) -> FastAPI:
    # Sin /docs ni /openapi.json públicos (API9:2023): el contrato se genera a docs/contratos/.
    app = FastAPI(title="C-06 ms-telemetría", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.include_router(crear_router(recibir, consultar, verificador_de_servicio(claves)))
    app.add_exception_handler(RequestValidationError, manejador_de_validacion(registrar_rechazo))
    app.add_exception_handler(StarletteHTTPException, manejador_de_http())
    app.add_exception_handler(Exception, manejador_generico())
    return app
