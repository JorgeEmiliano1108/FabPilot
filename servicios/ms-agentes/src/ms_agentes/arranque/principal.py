"""Inyección de dependencias de C-04 (TL-3): dominio y adaptadores se unen solo aquí."""
import logging
import os
import threading
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as HTTPException

from ..adaptadores.entrada.api import crear_router, manejador_de_http, manejador_de_validacion, manejador_generico
from ..adaptadores.entrada.seguridad import verificador_de_servicio
from ..correlacion import cabecera_de_correlacion, middleware_de_correlacion
from ..adaptadores.salida.clientes_http import (ClienteOutbox, verificar_tls)
from ..adaptadores.salida.registro_remoto import ManejadorRemotoDeLogs
from ..adaptadores.salida.token_servicio import emitir
from ..dominio.privacidad import enmascarar_texto
from .composicion import adaptadores_configurados, construir_ejecutor, construir_responder
from .config import clave_privada, claves_publicas, leer
from .recuperador import Recuperador


def agentes_habilitados() -> bool:
    """WP-06 / DT-44 / DT-120: interruptor leído en cada petición y en cada vuelta del outbox.

    Con `AGENTES_HABILITADOS_FILE` manda el archivo y solo un sí explícito enciende: ausente, vacío o ilegible
    significa apagado. Sin archivo (desarrollo, Render) manda `AGENTES_HABILITADOS`, encendido por defecto.
    """
    ruta = os.environ.get("AGENTES_HABILITADOS_FILE")
    if ruta:
        try:
            return Path(ruta).read_text().strip().lower() in ("true", "1", "yes", "on")
        except (OSError, UnicodeDecodeError):
            return False
    return (leer("AGENTES_HABILITADOS", "true") or "true").lower() not in ("false", "0", "no", "off")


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
    adaptadores = adaptadores_configurados()
    ejecutor = construir_ejecutor(adaptadores)
    # Ola 5: el outbox durable se activa explícitamente en producción; las pruebas lo dejan apagado.
    if (leer("OUTBOX_DURABLE", "false") or "false").lower() in {"1", "true", "si", "sí"}:
        outbox = ClienteOutbox(leer("URL_NUCLEO", "http://django:8000"), clave_privada("SA-02"))
        threading.Thread(target=Recuperador(outbox, ejecutor, habilitado=agentes_habilitados).bucle, daemon=True,
                         name="outbox-diagnosticos").start()
    return montar(ejecutor, claves_publicas(), responder=construir_responder(adaptadores),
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
