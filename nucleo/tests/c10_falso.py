"""Doble de C-10 para C-03: mismas rutas, respuestas y códigos de error que `ms-conocimiento`.

Las reglas de búsqueda y aprobación se prueban en el servicio (`test_reglas_sobre_postgres.py`); aquí solo importa qué pide
C-03 y cómo reacciona a lo que C-10 le contesta.
"""
import hashlib
import re
from email.message import Message
from urllib.error import HTTPError


class C10Falso:
    def __init__(self):
        self.documentos: dict[int, dict] = {}
        self.llamadas: list[str] = []
        self.falla: int | None = None  # código HTTP con el que responder a todo

    def pedir(self, base, ruta, *, cuenta, alcance, pyme_id, audiencia, espera, cuerpo=None):
        assert (cuenta, audiencia) == ("SA-02", "ms-conocimiento")
        self.llamadas.append(ruta)
        if self.falla:
            raise _error(self.falla)
        accion = re.fullmatch(r"/v1/manuales/(\d+)/(aprobar|rechazar)", ruta)
        if ruta == "/v1/manuales" and cuerpo is not None:
            assert alcance == "conocimiento:editar" and cuerpo["pyme_id"] == pyme_id
            huella = hashlib.sha256(cuerpo["markdown"].encode()).hexdigest()
            documento_id = len(self.documentos) + 1
            self.documentos[documento_id] = {**cuerpo, "id": documento_id, "hash_contenido": huella, "aprobado": False}
            return {"id": documento_id}
        if ruta == "/v1/manuales":
            return [{k: v for k, v in d.items() if k != "markdown"}
                    for d in self.documentos.values() if d["pyme_id"] == pyme_id]
        if accion:
            assert alcance == "conocimiento:editar"
            documento = self._propio(int(accion[1]), pyme_id)
            documento["aprobado"] = accion[2] == "aprobar"
            return {"id": documento["id"], "aprobado": documento["aprobado"]}
        return dict(self._propio(int(ruta.rsplit("/", 1)[1]), pyme_id))

    def _propio(self, documento_id, pyme_id):
        documento = self.documentos.get(documento_id)
        if documento is None or documento["pyme_id"] != pyme_id:
            raise _error(404)
        return documento


def _error(codigo):
    return HTTPError("https://ms-conocimiento:8000", codigo, "error", Message(), None)
