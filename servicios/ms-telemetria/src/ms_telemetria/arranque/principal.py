"""Inyección de dependencias: único lugar donde se unen dominio y adaptadores (Matriz §2.3)."""
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy import create_engine

from ..adaptadores.entrada.api import crear_router, manejador_de_http, manejador_de_validacion, manejador_generico
from ..adaptadores.entrada.seguridad import verificador_de_servicio
from ..adaptadores.salida import memoria
from ..adaptadores.salida.repositorios import RegistroDeRechazosSQL, RepositorioDispositivosSQL, RepositorioLecturasSQL
from ..dominio.casos_de_uso import ConsultarLecturas, RecibirLectura, RegistrarRechazoDeEsquema
from .config import claves_de_servicio, leer, url_base_de_datos


def _sobre_postgres(motor=None):
    motor = motor or create_engine(url_base_de_datos(), pool_pre_ping=True)
    return RepositorioDispositivosSQL(motor), RepositorioLecturasSQL(motor), RegistroDeRechazosSQL(motor)


def _en_memoria(motor=None):
    return memoria.RepositorioDispositivosMemoria(), memoria.RepositorioLecturasMemoria(), memoria.RegistroDeRechazosMemoria()


# TL-3: agregar otro proveedor de persistencia es agregar un módulo de adaptadores y una entrada aquí;
# el dominio no cambia ni ramifica por proveedor.
PERSISTENCIAS = {"postgres": _sobre_postgres, "memoria": _en_memoria}


def crear_persistencia(clave: str, motor=None):
    if clave not in PERSISTENCIAS:
        raise RuntimeError(f"PERSISTENCIA={clave!r} no existe; claves válidas: {', '.join(sorted(PERSISTENCIAS))}.")
    return PERSISTENCIAS[clave](motor)


def crear_app(motor=None, claves: dict[str, str] | None = None) -> FastAPI:
    clave = leer("PERSISTENCIA", "postgres")  # [Supuesto] nombre de la variable; el valor por defecto conserva el comportamiento actual
    dispositivos, lecturas, rechazos = crear_persistencia(clave, motor)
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
