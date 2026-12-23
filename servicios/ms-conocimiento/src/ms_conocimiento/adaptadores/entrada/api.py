"""API interna de C-10. Solo SA-02, con alcances `conocimiento:leer` y `conocimiento:editar`."""
import hashlib
import logging
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..salida import repositorio
from ...dominio.errores import ConflictoDeAprobacion
from ...correlacion import middleware_de_correlacion
from .seguridad import RESPUESTAS_DE_ERROR, problema, CuentaDeServicio, registrar_denegacion, verificador_de_servicio

registro = logging.getLogger(__name__)

# /salud es operativa y pública: fuera del router que declara RESPUESTAS_DE_ERROR (no usa token ni cuerpo).
router_publico = APIRouter(prefix="/v1")


@router_publico.get("/salud")
def salud():
    return {"estado": "ok"}


# DT-94: toda entrada tiene cota. La dimensión es la de la columna `vector(1024)` (ADR 0044).
DIMENSION_EMBEDDING = 1024
MAX_TEXTO_CORTO = 200
MAX_URL = 2000
MAX_CONSULTA = 2000
MAX_MARKDOWN = 2_000_000
Corto = Annotated[str, Field(min_length=1, max_length=MAX_TEXTO_CORTO)]


class Busqueda(BaseModel):
    model_config = ConfigDict(extra="forbid")
    marca: Corto
    modelo: Corto
    consulta: Annotated[str, Field(min_length=1, max_length=MAX_CONSULTA)]
    # `allow_inf_nan=False` rechaza NaN e infinito; el tamaño exacto evita el recorte silencioso.
    embedding: list[Annotated[float, Field(allow_inf_nan=False)]] | None = Field(
        default=None, min_length=DIMENSION_EMBEDDING, max_length=DIMENSION_EMBEDDING)
    top_k: int = Field(default=5, ge=1, le=10)


class ManualNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pyme_id: int
    marca: Corto
    modelo: Corto
    fuente: Corto
    url: Annotated[str, Field(min_length=1, max_length=MAX_URL)]
    hash_contenido: Annotated[str, Field(min_length=1, max_length=128)]
    markdown: Annotated[str, Field(min_length=1, max_length=MAX_MARKDOWN)]


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pyme_id: int


# DT-124: las respuestas se declaran para que el contrato publicado diga qué devuelve cada ruta. `extra="forbid"` hace que un campo
# de más del repositorio falle aquí en vez de recortarse en silencio.
class _Respuesta(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Fragmento(_Respuesta):
    fragmento_id: int
    documento_id: int
    pagina: int
    texto: str
    fuente: str
    url: str
    fecha_verificacion: str
    hash_contenido: str
    aprobado: bool


class Manual(_Respuesta):
    id: int
    pyme_id: int
    marca: str
    modelo: str
    fuente: str
    url: str
    hash_contenido: str
    aprobado: bool


class ManualCompleto(Manual):
    markdown: str


class Creado(_Respuesta):
    id: int


class Estado(_Respuesta):
    id: int
    aprobado: bool


def _errores(*estados: int) -> dict:
    """404 y 409 propios de una ruta, con el mismo cuerpo de problema que los comunes."""
    return {e: {**RESPUESTAS_DE_ERROR[403], "description": HTTPStatus(e).phrase} for e in estados}


def crear_router(verificar, repo=repositorio) -> APIRouter:
    router = APIRouter(prefix="/v1", responses=RESPUESTAS_DE_ERROR)  # errores RFC 9457 (ADR 0016)

    def exigir(cuenta: CuentaDeServicio, alcance: str, pyme_id: int):
        if cuenta.cuenta != "SA-02" or alcance not in cuenta.alcances or cuenta.pyme_id != pyme_id:
            raise HTTPException(403, "No tienes permiso sobre este conocimiento.")

    @router.post("/buscar", response_model=list[Fragmento])
    def buscar(cuerpo: Busqueda, cuenta: Annotated[CuentaDeServicio, Depends(verificar)]):
        exigir(cuenta, "conocimiento:leer", cuenta.pyme_id)
        return repo.buscar(pyme_id=cuenta.pyme_id, marca=cuerpo.marca, modelo=cuerpo.modelo,
                           consulta=cuerpo.consulta, embedding=cuerpo.embedding, top_k=cuerpo.top_k)

    @router.get("/manuales", response_model=list[Manual])
    def listar(cuenta: Annotated[CuentaDeServicio, Depends(verificar)]):
        exigir(cuenta, "conocimiento:leer", cuenta.pyme_id)
        return repo.listar(pyme_id=cuenta.pyme_id)

    @router.get("/manuales/{documento_id}", response_model=ManualCompleto, responses=_errores(404))
    def obtener(documento_id: int, cuenta: Annotated[CuentaDeServicio, Depends(verificar)]):
        exigir(cuenta, "conocimiento:leer", cuenta.pyme_id)
        documento = repo.obtener(pyme_id=cuenta.pyme_id, documento_id=documento_id)
        if documento is None:
            raise HTTPException(404, "Ese Manual no existe en tu PYME.")
        return documento

    @router.post("/manuales", status_code=201, response_model=Creado)
    def crear_manual(cuerpo: ManualNuevo, cuenta: Annotated[CuentaDeServicio, Depends(verificar)]):
        exigir(cuenta, "conocimiento:editar", cuerpo.pyme_id)
        # DT-94: el hash lo calcula el servidor; el `hash_contenido` del cuerpo se acepta por compatibilidad y se ignora.
        huella = hashlib.sha256(cuerpo.markdown.encode()).hexdigest()
        documento_id = repo.registrar_manual(pyme_id=cuerpo.pyme_id, marca=cuerpo.marca, modelo=cuerpo.modelo,
                                             fuente=cuerpo.fuente, url=cuerpo.url, hash_contenido=huella,
                                             markdown=cuerpo.markdown)
        return {"id": documento_id}

    @router.post("/manuales/{documento_id}/aprobar", response_model=Estado, responses=_errores(404, 409))
    def aprobar(documento_id: int, cuerpo: Decision, cuenta: Annotated[CuentaDeServicio, Depends(verificar)]):
        exigir(cuenta, "conocimiento:editar", cuerpo.pyme_id)
        try:
            aprobado = repo.aprobar(pyme_id=cuerpo.pyme_id, documento_id=documento_id)
        except ConflictoDeAprobacion:
            raise HTTPException(409, "Otra aprobación de esta máquina se aplicó a la vez; vuelve a intentarlo.") from None
        if not aprobado:
            raise HTTPException(404, "Ese Manual no existe en tu PYME.")
        return {"id": documento_id, "aprobado": True}

    @router.post("/manuales/{documento_id}/rechazar", response_model=Estado, responses=_errores(404))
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
