"""Inyección de dependencias de C-04 (TL-3): dominio y adaptadores se unen solo aquí."""
import logging
import os
import threading
from pathlib import Path
from typing import NamedTuple

import httpx
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as HTTPException

from ..adaptadores.entrada.api import crear_router, manejador_de_http, manejador_de_validacion, manejador_generico
from ..adaptadores.entrada.seguridad import verificador_de_servicio
from ..correlacion import cabecera_de_correlacion, middleware_de_correlacion
from ..adaptadores.salida import memoria
from ..adaptadores.salida.catalogo_semilla import BuscadorCatalogoSemilla
from ..adaptadores.salida.clientes_http import (ClienteConocimiento, ClienteNucleo, ClienteOutbox, ClientePrediccion,
                                                ClienteTelemetria, verificar_tls)
from ..adaptadores.salida.registro_remoto import ManejadorRemotoDeLogs
from ..adaptadores.salida.token_servicio import emitir
from ..dominio.privacidad import enmascarar_texto
from ..adaptadores.salida.grafo_langgraph import EjecutorLangGraph
from ..adaptadores.salida.modelo_nim import ModeloNim
from ..adaptadores.salida.modelo_y_trazas import TrazadorEnLog, TrazadorLangSmith
from ..dominio.casos_de_uso import EjecutarDiagnostico
from ..dominio.conversacion import ResponderConversacion
from ..dominio.herramientas import HerramientasDeAlerta
from ..dominio.modelos import ContextoDeAlerta, MetadatosDeMaquina
from .config import clave_privada, claves_publicas, exigir_modo_desarrollo, leer
from .recuperador import Recuperador


class Adaptadores(NamedTuple):
    lecturas: object      # T-01
    riesgo: object        # T-02
    paros: object         # T-03
    repuestos: object     # T-04
    borradores: object    # T-05
    modelo: object        # E-01
    trazador: object      # E-02
    fichas: object        # T-06 (ADR 0030)
    conocimiento: object  # T-07 (ADR 0044)
    nombres: object       # RNF-06: proveedor de nombres de la PYME para enmascarar
    registro: object      # persistencia del Diagnóstico en C-03 con SA-02


def _sobre_http() -> Adaptadores:
    clave = clave_privada("SA-02")
    nucleo = ClienteNucleo(leer("URL_NUCLEO", "http://django:8000"), clave)
    if leer("LANGSMITH_API_KEY"):
        from langsmith import Client
        trazador = TrazadorLangSmith(Client(api_key=leer("LANGSMITH_API_KEY")))
    else:
        trazador = TrazadorEnLog()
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
                       memoria.BuscadorDeRepuestosMemoria(), memoria.CreadorDeBorradoresMemoria(), memoria.ModeloDeLenguajeMemoria(), memoria.TrazadorMemoria(),
                       None, memoria.BuscadorDeConocimientoMemoria(), memoria.ProveedorDeNombresMemoria(),
                       memoria.RegistroDeDiagnosticosMemoria())


ADAPTADORES = {"http": _sobre_http, "memoria": _en_memoria}
SOLO_DESARROLLO = {"memoria"}  # DT-29: no arrancan en producción


def crear_adaptadores(clave: str) -> Adaptadores:
    if clave not in ADAPTADORES:
        raise RuntimeError(f"ADAPTADORES={clave!r} no existe; claves válidas: {', '.join(sorted(ADAPTADORES))}.")
    if clave in SOLO_DESARROLLO:
        exigir_modo_desarrollo("ADAPTADORES", clave)
    return ADAPTADORES[clave]()


def construir_ejecutor() -> EjecutarDiagnostico:
    a = crear_adaptadores(leer("ADAPTADORES", "http"))
    return EjecutarDiagnostico(
        EjecutorLangGraph(a.modelo, a.nombres), a.trazador,
        lambda ctx: HerramientasDeAlerta(ctx, a.lecturas, a.riesgo, a.paros, a.repuestos, a.borradores,
                                         fichas=a.fichas, conocimiento=a.conocimiento),
        registro=a.registro, nombres_a_enmascarar=a.nombres,
    )


def construir_responder() -> ResponderConversacion:
    """Solo herramientas de lectura: la Conversación nunca ve T-04 ni T-05 (ADR 0052)."""
    a = crear_adaptadores(leer("ADAPTADORES", "http"))

    def herramientas(pyme_id, maquina_id, marca="", modelo=""):
        return HerramientasDeAlerta(
            ContextoDeAlerta(pyme_id=pyme_id, maquina_id=maquina_id, alerta_id=0,
                             metadatos=MetadatosDeMaquina(marca=marca, modelo=modelo)),
            a.lecturas, a.riesgo, a.paros, a.repuestos, a.borradores,
            fichas=a.fichas, conocimiento=a.conocimiento,
        )

    return ResponderConversacion(
        lecturas=lambda p, m: herramientas(p, m).t01_leer_lecturas("AG-02"),
        riesgo=lambda p, m: herramientas(p, m).t02_consultar_riesgo("AG-03"),
        paros=lambda p, m: herramientas(p, m).t03_leer_historial_paros("AG-03"),
        ficha=lambda marca, modelo, p: (
            herramientas(p, 0, marca, modelo).t06_consultar_ficha("AG-05") if marca and modelo else None),
        conocimiento=lambda p, marca, modelo, consulta: (
            herramientas(p, 0, marca, modelo).t07_buscar_conocimiento("AG-05") if marca and modelo else []),
        modelo=a.modelo, trazador=a.trazador, nombres_a_enmascarar=a.nombres,
    )


def agentes_habilitados() -> bool:
    """WP-06 / DT-44: interruptor leído en cada petición, no capturado al arrancar.

    Con `AGENTES_HABILITADOS_FILE` el operador cambia el valor escribiendo el archivo montado:
    no hace falta reconstruir ni redesplegar la imagen. Sin archivo, la variable de entorno
    manda y el valor por defecto es `true` para no tumbar el diagnóstico existente.
    """
    ruta = os.environ.get("AGENTES_HABILITADOS_FILE")
    if ruta:
        try:
            valor = Path(ruta).read_text().strip()
        except OSError:
            return True
    else:
        valor = leer("AGENTES_HABILITADOS", "true") or "true"
    return valor.lower() not in ("false", "0", "no", "off")


def configurar_logs_remotos() -> None:
    """Copia en C-03 de los eventos de seguridad del servicio para el panel de R-05.

    Sin `URL_NUCLEO` no hace nada: las pruebas y el modo sin red no abren un hilo de envío.
    """
    url = leer("URL_NUCLEO", "")
    if not url:
        return
    cliente = httpx.Client(base_url=url, timeout=2.0, follow_redirects=False, verify=verificar_tls())
    clave = clave_privada("SA-02")

    def enviar(eventos: list[dict]) -> None:
        token = emitir("SA-02", clave, "logs:escribir", 0, audiencia="nucleo")
        cliente.post("/api/interno/v1/logs/", json={"eventos": eventos},
                     headers={"Authorization": f"Bearer {token}", **cabecera_de_correlacion()})

    logging.getLogger("seguridad").addHandler(
        ManejadorRemotoDeLogs(componente="ms-agentes", enviar=enviar, enmascarar=enmascarar_texto))


def crear_app() -> FastAPI:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    configurar_logs_remotos()
    ejecutor = construir_ejecutor()
    # Ola 5: el outbox durable se activa explícitamente en producción; las pruebas lo dejan apagado.
    if (leer("OUTBOX_DURABLE", "false") or "false").lower() in {"1", "true", "si", "sí"}:
        outbox = ClienteOutbox(leer("URL_NUCLEO", "http://django:8000"), clave_privada("SA-02"))
        threading.Thread(target=Recuperador(outbox, ejecutor).bucle, daemon=True,
                         name="outbox-diagnosticos").start()
    return montar(ejecutor, claves_publicas(), responder=construir_responder(),
                  esta_habilitado=agentes_habilitados)


def montar(ejecutar, claves: dict, lanzar=None, responder=None, esta_habilitado=None) -> FastAPI:
    app = FastAPI(title="C-04 ms-agentes", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.middleware("http")(middleware_de_correlacion)

    # /salud es operativa y pública: fuera del router que declara RESPUESTAS_DE_ERROR (ni token ni cuerpo).
    @app.get("/v1/salud", responses={200: {"description": "Estado del servicio"}})
    def salud():
        return {"estado": "ok", "agentes_habilitados": bool((esta_habilitado or (lambda: True))())}

    app.include_router(crear_router(ejecutar, verificador_de_servicio(claves, audiencia="ms-agentes"), lanzar=lanzar, responder=responder,
                                    esta_habilitado=esta_habilitado))
    app.add_exception_handler(RequestValidationError, manejador_de_validacion())
    app.add_exception_handler(HTTPException, manejador_de_http())
    app.add_exception_handler(Exception, manejador_generico())
    return app
