"""RNF-06 / ADR 0026: la traza enmascarada tiene siempre un destino durable.

El registro local se escribe ANTES de intentar el destino externo (LangSmith). Si el externo falla, se registra
el fallo y se conserva la traza local: el 100 % de las ejecuciones queda trazado sin depender de un servicio remoto.
"""
import json
import logging

registro = logging.getLogger("trazas")


class TrazadorConRespaldo:
    def __init__(self, externo, registro_local=None):
        self._externo = externo
        self._registro_local = registro_local or self._registrar_en_log

    @staticmethod
    def _registrar_en_log(traza: dict) -> None:
        registro.info(json.dumps(traza, ensure_ascii=False, default=str))

    def registrar(self, traza: dict) -> None:
        self._registro_local(traza)
        try:
            self._externo.registrar(traza)
        except Exception:
            registro.exception("No se pudo registrar la traza en el destino externo; queda el registro local")
