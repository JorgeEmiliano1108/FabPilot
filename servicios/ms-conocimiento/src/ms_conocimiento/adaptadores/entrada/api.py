"""API interna de C-10. Solo SA-02, con alcances `conocimiento:leer` y `conocimiento:editar`."""
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..salida import repositorio
from ...correlacion import middleware_de_correlacion
from .seguridad import RESPUESTAS_DE_ERROR, problema, CuentaDeServicio, registrar_denegacion, verificador_de_servicio

registro = logging.getLogger(__name__)

# /salud es operativa y pública: fuera del router que declara RESPUESTAS_DE_ERROR (no usa token ni cuerpo).
router_publico = APIRouter(prefix="/v1")


@router_publico.get("/salud")
def salud():
    return {"estado": "ok"}


class Busqueda(BaseModel):
    model_config = ConfigDict(extra="forbid")
    marca: str
    modelo: str
    consulta: str
    embedding: list[float] | None = None
    top_k: int = 5


class ManualNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pyme_id: int
    marca: str
    modelo: str
    fuente: str
    url: str
    hash_contenido: str
    markdown: str


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pyme_id: int


def crear_router(verificar, repo=repositorio) -> APIRouter:
    router = APIRouter(prefix="/v1", responses=RESPUESTAS_DE_ERROR)  # errores RFC 9457 (ADR 0016)

    def exigir(cuenta: CuentaDeServicio, alcance: str, pyme_id: int):
        if cuenta.cuenta != "SA-02" or alcance not in cuenta.alcances or cuenta.pyme_id != pyme_id:
            raise HTTPException(403, "No tienes permiso sobre este conocimiento.")

    @router.post("/buscar")
    def buscar(cuerpo: Busqueda, cuenta: Annotated[CuentaDeServicio, Depends(verificar)]):
        exigir(cuenta, "conocimiento:leer", cuenta.pyme_id)
        return repo.buscar(pyme_id=cuenta.pyme_id, marca=cuerpo.marca, modelo=cuerpo.modelo,
                           consulta=cuerpo.consulta, embedding=cuerpo.embedding, top_k=cuerpo.top_k)

    @router.get("/manuales")
    def listar(cuenta: Annotated[CuentaDeServicio, Depends(verificar)]):
        exigir(cuenta, "conocimiento:leer", cuenta.pyme_id)
        return repo.listar(pyme_id=cuenta.pyme_id)

    @router.get("/manuales/{documento_id}")
    def obtener(documento_id: int, cuenta: Annotated[CuentaDeServicio, Depends(verificar)]):
        exigir(cuenta, "conocimiento:leer", cuenta.pyme_id)
        documento = repo.obtener(pyme_id=cuenta.pyme_id, documento_id=documento_id)
        if documento is None:
            raise HTTPException(404, "Ese Manual no existe en tu PYME.")
        return documento

    @router.post("/manuales", status_code=201)
    def crear_manual(cuerpo: ManualNuevo, cuenta: Annotated[CuentaDeServicio, Depends(verificar)]):
        exigir(cuenta, "conocimiento:editar", cuerpo.pyme_id)
        documento_id = repo.crear_documento(pyme_id=cuerpo.pyme_id, marca=cuerpo.marca, modelo=cuerpo.modelo,
                                            fuente=cuerpo.fuente, url=cuerpo.url,
                                            hash_contenido=cuerpo.hash_contenido, markdown=cuerpo.markdown)
        repo.indexar(pyme_id=cuerpo.pyme_id, documento_id=documento_id, marca=cuerpo.marca, modelo=cuerpo.modelo,
                     hash_contenido=cuerpo.hash_contenido, markdown=cuerpo.markdown)
        return {"id": documento_id}

    @router.post("/manuales/{documento_id}/aprobar")
    def aprobar(documento_id: int, cuerpo: Decision, cuenta: Annotated[CuentaDeServicio, Depends(verificar)]):
        exigir(cuenta, "conocimiento:editar", cuerpo.pyme_id)
        if not repo.aprobar(pyme_id=cuerpo.pyme_id, documento_id=documento_id):
            raise HTTPException(404, "Ese Manual no existe en tu PYME.")
        return {"id": documento_id, "aprobado": True}

    @router.post("/manuales/{documento_id}/rechazar")
    def rechazar(documento_id: int, cuerpo: Decision, cuenta: Annotated[CuentaDeServicio, Depends(verificar)]):
        exigir(cuenta, "conocimiento:editar", cuerpo.pyme_id)
        if not repo.rechazar(pyme_id=cuerpo.pyme_id, documento_id=documento_id):
            raise HTTPException(404, "Ese Manual no existe en tu PYME.")
        return {"id": documento_id, "aprobado": False}

    return router


def crear_app(claves=None, repo=repositorio) -> FastAPI:
    from ...arranque.config import claves_publicas

    claves = claves if claves is not None else claves_publicas()
    app = FastAPI(title="C-10 ms-conocimiento", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.middleware("http")(middleware_de_correlacion)
    app.include_router(router_publico)
    app.include_router(crear_router(verificador_de_servicio(claves, audiencia="ms-conocimiento"), repo))

    async def manejador_de_validacion(_request, exc: RequestValidationError):
        campos = sorted({".".join(str(p) for p in e["loc"][1:]) or str(e["loc"][0]) for e in exc.errors()})
        return problema(422, "La solicitud no cumple el esquema.", campos=campos)

    async def manejador(request, exc: StarletteHTTPException):
        registrar_denegacion(request, exc)
        return problema(exc.status_code, str(exc.detail), cabeceras=getattr(exc, "headers", None))

    async def generico(_request, exc: Exception):
        registro.exception("Error no controlado", exc_info=exc)
        return problema(500, "Ocurrió un error. Inténtalo de nuevo.")

    app.add_exception_handler(RequestValidationError, manejador_de_validacion)
    app.add_exception_handler(StarletteHTTPException, manejador)
    app.add_exception_handler(Exception, generico)
    return app
