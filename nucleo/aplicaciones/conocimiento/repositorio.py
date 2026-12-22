"""Puerto de C-03 hacia el conocimiento: todo vive en C-10 (ADR 0049) y aquí solo se pide por HTTP con SA-02.

La PYME viaja en el token. Los errores de C-10 se traducen para que la API responda lo que corresponde y no un 500.
"""
import urllib.error
from typing import Any, cast

from rest_framework.exceptions import APIException

from nucleo_comun import cliente_interno
from nucleo_comun.entorno import leer

_URL = leer("URL_CONOCIMIENTO", "")


class ConocimientoNoDisponible(APIException):
    status_code = 503
    default_detail = "El conocimiento no está disponible. Inténtalo más tarde."


class ConflictoDeAprobacion(APIException):
    status_code = 409
    default_detail = "Otra aprobación de esta máquina se aplicó a la vez; vuelve a intentarlo."


class SolicitudRechazada(APIException):
    status_code = 422
    default_detail = "El conocimiento rechazó la solicitud: revisa los campos."


class _Ausente(Exception):
    pass


def _llamar(ruta: str, pyme_id: int, alcance: str, cuerpo: dict[str, Any] | None = None) -> Any:
    if not _URL:
        raise ConocimientoNoDisponible()
    try:
        return cliente_interno.pedir(_URL, ruta, cuenta="SA-02", alcance=alcance, pyme_id=pyme_id,
                                     audiencia="ms-conocimiento", espera=5.0, cuerpo=cuerpo)
    except urllib.error.HTTPError as error:
        error.close()
        if error.code == 404:
            raise _Ausente() from None
        traducido = {409: ConflictoDeAprobacion, 422: SolicitudRechazada}.get(error.code, ConocimientoNoDisponible)
        raise traducido() from None
    except OSError:
        raise ConocimientoNoDisponible() from None


def buscar(*, pyme_id: int, marca: str, modelo: str, consulta: str,
           embedding: list[float] | None = None, top_k: int = 5) -> list[dict[str, Any]]:
    cuerpo = {"marca": marca, "modelo": modelo, "consulta": consulta, "embedding": embedding, "top_k": top_k}
    return cast("list[dict[str, Any]]", _llamar("/v1/buscar", pyme_id, "conocimiento:leer", cuerpo))


def listar(*, pyme_id: int) -> list[dict[str, Any]]:
    return cast("list[dict[str, Any]]", _llamar("/v1/manuales", pyme_id, "conocimiento:leer"))


def obtener(*, pyme_id: int, documento_id: int) -> dict[str, Any] | None:
    try:
        return cast("dict[str, Any]", _llamar(f"/v1/manuales/{documento_id}", pyme_id, "conocimiento:leer"))
    except _Ausente:
        return None


def crear_documento(*, pyme_id: int, marca: str, modelo: str, fuente: str, url: str,
                    hash_contenido: str, markdown: str) -> int:
    """C-10 lo indexa al crearlo y calcula su propio hash; queda sin aprobar."""
    cuerpo = {"pyme_id": pyme_id, "marca": marca, "modelo": modelo, "fuente": fuente, "url": url,
              "hash_contenido": hash_contenido, "markdown": markdown}
    return int(_llamar("/v1/manuales", pyme_id, "conocimiento:editar", cuerpo)["id"])


def _decidir(accion: str, pyme_id: int, documento_id: int) -> bool:
    try:
        _llamar(f"/v1/manuales/{documento_id}/{accion}", pyme_id, "conocimiento:editar", {"pyme_id": pyme_id})
    except _Ausente:
        return False
    return True


def aprobar(*, pyme_id: int, documento_id: int) -> bool:
    return _decidir("aprobar", pyme_id, documento_id)


def rechazar(*, pyme_id: int, documento_id: int) -> bool:
    return _decidir("rechazar", pyme_id, documento_id)
