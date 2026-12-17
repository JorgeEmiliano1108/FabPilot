"""Inyección de dependencias: único lugar donde se unen dominio y adaptadores (Matriz §2.3)."""
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy import create_engine

from ..adaptadores.entrada.api import crear_router, manejador_de_http, manejador_de_validacion, manejador_generico, router_publico
from ..adaptadores.entrada.seguridad import verificador_de_servicio
from ..correlacion import middleware_de_correlacion
from ..adaptadores.salida import memoria
from ..adaptadores.salida.repositorios import RegistroDeRechazosSQL, RepositorioDispositivosSQL, RepositorioLecturasSQL
from ..dominio.casos_de_uso import ConsultarLecturas, RecibirLectura, RegistrarRechazoDeEsquema, ResumirCalidad
from .base_de_datos import url_base_de_datos
from .config import claves_publicas, exigir_modo_desarrollo, leer


def _sobre_postgres(motor=None):
    motor = motor or create_engine(url_base_de_datos(), pool_pre_ping=True)
    return RepositorioDispositivosSQL(motor), RepositorioLecturasSQL(motor), RegistroDeRechazosSQL(motor)


def _en_memoria(motor=None):
    return memoria.RepositorioDispositivosMemoria(), memoria.RepositorioLecturasMemoria(), memoria.RegistroDeRechazosMemoria()


# TL-3: agregar otro proveedor de persistencia es agregar un módulo de adaptadores y una entrada aquí;
# el dominio no cambia ni ramifica por proveedor.
PERSISTENCIAS = {"postgres": _sobre_postgres, "memoria": _en_memoria}
SOLO_DESARROLLO = {"memoria"}   # DT-29: no arrancan en producción


def crear_persistencia(clave: str, motor=None):
    if clave not in PERSISTENCIAS:
        raise RuntimeError(f"PERSISTENCIA={clave!r} no existe; claves válidas: {', '.join(sorted(PERSISTENCIAS))}.")
    if clave in SOLO_DESARROLLO:
        exigir_modo_desarrollo("PERSISTENCIA", clave)
    return PERSISTENCIAS[clave](motor)


def crear_app(motor=None, claves: dict | None = None) -> FastAPI:
    clave = leer("PERSISTENCIA", "postgres")  # por defecto, producción; memoria exige MODO=desarrollo (DT-29)
    dispositivos, lecturas, rechazos = crear_persistencia(clave, motor)
    return montar(
        RecibirLectura(dispositivos, lecturas, rechazos), ConsultarLecturas(lecturas), ResumirCalidad(rechazos),
        RegistrarRechazoDeEsquema(dispositivos, rechazos), claves if claves is not None else claves_publicas(),
    )


def montar(recibir, consultar, resumir_calidad, registrar_rechazo, claves: dict) -> FastAPI:
    # Sin /docs ni /openapi.json públicos (API9:2023): el contrato se genera a docs/contratos/.
    app = FastAPI(title="C-06 ms-telemetría", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.middleware("http")(middleware_de_correlacion)
    app.include_router(router_publico)
    app.include_router(crear_router(recibir, consultar, resumir_calidad, verificador_de_servicio(claves, audiencia="ms-telemetria")))
    app.add_exception_handler(RequestValidationError, manejador_de_validacion(registrar_rechazo))
    app.add_exception_handler(StarletteHTTPException, manejador_de_http())
    app.add_exception_handler(Exception, manejador_generico())
    return app
