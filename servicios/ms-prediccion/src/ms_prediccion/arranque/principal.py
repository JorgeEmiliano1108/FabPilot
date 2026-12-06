"""Inyección de dependencias de C-05."""
from fastapi import FastAPI
from sqlalchemy import create_engine
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..adaptadores.entrada.api import crear_router, manejador_de_http, manejador_generico
from ..adaptadores.entrada.seguridad import verificador_de_servicio
from ..correlacion import middleware_de_correlacion
from ..adaptadores.salida import memoria
from ..adaptadores.salida.almacen_sql import AlmacenPostgres
from ..adaptadores.salida.clientes_http import ClienteAlertasNucleo, ClienteDiagnosticosC04, ClienteTelemetria
from ..adaptadores.salida.modelo_red import ModeloRedNeuronal
from ..adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria
from ..dominio.casos_de_uso import ConsultarRiesgo, EvaluarLote, EvaluarMaquina
from .base_de_datos import url_base_de_datos
from .config import clave_privada, claves_publicas, exigir_modo_desarrollo, leer


def _sobre_http():
    clave = clave_privada("SA-03")
    # ADR 0055: el riesgo se persiste en su propia base. El motor se crea en el primer uso,
    # así que arrancar no exige conectar y las pruebas sin base no se ven afectadas.
    almacen = AlmacenPostgres(lambda: create_engine(url_base_de_datos(), pool_pre_ping=True))
    return (ClienteTelemetria(leer("URL_TELEMETRIA", "http://ms-telemetria:8000"), clave), ModeloRedNeuronal(),
            ClienteAlertasNucleo(leer("URL_NUCLEO", "http://django:8000"), clave), almacen)


def _en_memoria():
    return memoria.ProveedorDeLecturasMemoria(), ModeloRedNeuronal(), memoria.PublicadorDeAlertasMemoria(), AlmacenEnMemoria()


# TL-3: agregar otro proveedor es agregar un módulo de adaptadores y una entrada aquí; el dominio no cambia.
ADAPTADORES = {"http": _sobre_http, "memoria": _en_memoria}
SOLO_DESARROLLO = {"memoria"}   # DT-29: no arrancan en producción


def crear_adaptadores(clave: str):
    """Devuelve (lecturas, modelo, alertas, almacén) para la clave dada."""
    if clave not in ADAPTADORES:
        raise RuntimeError(f"ADAPTADORES={clave!r} no existe; claves válidas: {', '.join(sorted(ADAPTADORES))}.")
    if clave in SOLO_DESARROLLO:
        exigir_modo_desarrollo("ADAPTADORES", clave)
    return ADAPTADORES[clave]()


def construir_casos_de_uso():
    clave = leer("ADAPTADORES", "http")  # por defecto, producción; memoria exige MODO=desarrollo (DT-29)
    lecturas, modelo, alertas, almacen = crear_adaptadores(clave)
    return EvaluarMaquina(lecturas, modelo, alertas, almacen), ConsultarRiesgo(almacen)


def construir_evaluador_de_lote(evaluar: EvaluarMaquina | None = None) -> EvaluarLote:
    """ADR 0014: el lote lo dispara el temporizador externo; aquí queda construido y listo, nunca descartado.

    El cliente de C-04 carga su privada SA-01 de forma perezosa: si no está, falla cerrado al solicitar.
    """
    return EvaluarLote(evaluar or construir_casos_de_uso()[0],
                       ClienteDiagnosticosC04(leer("URL_AGENTES", "http://ms-agentes:8000")))


def crear_app() -> FastAPI:
    evaluar, consultar = construir_casos_de_uso()
    app = montar(consultar, claves_publicas())
    app.state.evaluar_lote = construir_evaluador_de_lote(evaluar)
    return app


def montar(consultar_riesgo, claves: dict) -> FastAPI:
    app = FastAPI(title="C-05 ms-predicción", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.middleware("http")(middleware_de_correlacion)
    app.include_router(crear_router(consultar_riesgo, verificador_de_servicio(claves)))
    app.add_exception_handler(StarletteHTTPException, manejador_de_http())
    app.add_exception_handler(Exception, manejador_generico())
    return app
