"""Inyección de dependencias de C-05."""
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from sqlalchemy import create_engine
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..adaptadores.entrada.api import crear_router, manejador_de_http, manejador_de_validacion, manejador_generico, router_publico
from ..adaptadores.entrada.seguridad import verificador_de_servicio
from ..correlacion import middleware_de_correlacion
from ..adaptadores.salida import memoria
from ..adaptadores.salida.almacen_sql import AlmacenPostgres, RegistroPrediccionesSQL
from ..adaptadores.salida.clientes_http import (ClienteAlertasNucleo,
                                                ClienteMaquinasNucleo, ClienteTelemetria)
from ..adaptadores.salida.modelo_red import ModeloRedNeuronal
from ..adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria
from ..dominio.casos_de_uso import ConsultarRiesgo, DispararLote, EvaluarLote, EvaluarMaquina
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


def construir_evaluador_de_lote(evaluar: EvaluarMaquina | None = None, registro=None) -> EvaluarLote:
    """ADR 0014: el lote lo dispara el temporizador externo; aquí queda construido y listo, nunca descartado.

    El diagnóstico lo pide C-03 por el outbox (ADR 0061); solo el sembrador de demo llama a C-04 de forma directa.
    ADR 0055: cada evaluación se registra en `pg-riesgo` a través de un puerto de salida.
    """
    registro = registro if registro is not None else RegistroPrediccionesSQL(
        lambda: create_engine(url_base_de_datos(), pool_pre_ping=True))
    # DT-117: sin petición directa a C-04. C-05 no tiene la privada de SA-01 y el outbox de C-03 ya entrega el diagnóstico.
    return EvaluarLote(evaluar or construir_casos_de_uso()[0], None, registro=registro)


def construir_disparador(evaluar_lote: EvaluarLote | None = None) -> DispararLote:
    """Une al proveedor de máquinas de C-03 con el lote; una sola operación sin argumentos."""
    clave = clave_privada("SA-03")
    return DispararLote(ClienteMaquinasNucleo(leer("URL_NUCLEO", "http://django:8000"), clave),
                        evaluar_lote or construir_evaluador_de_lote())


def crear_app() -> FastAPI:
    evaluar, consultar = construir_casos_de_uso()
    lote = construir_evaluador_de_lote(evaluar)
    disparador = construir_disparador(lote)
    app = montar(consultar, claves_publicas(), disparador, leer("LOTE_CLAVE"))
    app.state.evaluar_lote = lote
    app.state.disparar_lote = disparador
    return app


def montar(consultar_riesgo, claves: dict, disparar_lote=None, clave_de_lote: str | None = None) -> FastAPI:
    app = FastAPI(title="C-05 ms-predicción", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.middleware("http")(middleware_de_correlacion)
    app.include_router(router_publico)
    app.include_router(crear_router(consultar_riesgo, verificador_de_servicio(claves, audiencia="ms-prediccion"), disparar_lote, clave_de_lote))
    app.add_exception_handler(RequestValidationError, manejador_de_validacion())
    app.add_exception_handler(StarletteHTTPException, manejador_de_http())
    app.add_exception_handler(Exception, manejador_generico())
    return app
