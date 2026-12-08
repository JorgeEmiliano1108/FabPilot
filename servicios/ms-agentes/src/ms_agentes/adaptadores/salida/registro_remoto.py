"""Envía los eventos del logger `seguridad` a C-03 sin bloquear la petición ni tumbar el servicio.

El transporte lo pone el servicio (`enviar`): esta clase no conoce URL, tokens ni HTTP.
Una cola acotada y un hilo propio garantizan que un fallo de red se descarte en silencio.
"""
import logging
import queue
import threading


class ManejadorRemotoDeLogs(logging.Handler):
    def __init__(self, *, componente: str, enviar, enmascarar=None, maximo: int = 200,
                 lote: int = 20, intervalo: float = 1.0):
        super().__init__()
        self._componente = componente
        self._enviar = enviar
        self._enmascarar = enmascarar or (lambda texto: texto)
        self._lote = lote
        self._intervalo = intervalo
        self._cola: queue.Queue = queue.Queue(maxsize=maximo)
        self._parar = threading.Event()
        self._local = threading.local()
        self._hilo = threading.Thread(target=self._bucle, daemon=True, name=f"logs-{componente}")
        self._hilo.start()

    def emit(self, record):
        if getattr(self._local, "enviando", False):
            return
        try:
            self._cola.put_nowait(self._evento(record))
        except queue.Full:
            pass

    def _evento(self, record) -> dict:
        campos = getattr(record, "campos", None) or {}
        nivel = {"WARNING": "aviso", "ERROR": "error", "CRITICAL": "critico"}.get(record.levelname, "info")
        mensaje = str(campos.get("mensaje") or record.getMessage())
        return {
            "nivel": nivel,
            "componente": self._componente[:40],
            "evento": str(campos.get("evento") or record.name)[:64],
            "mensaje": self._enmascarar(mensaje)[:500],
            "solicitud": str(campos.get("solicitud") or "")[:64],
            "traza_id": str(campos.get("traza_id") or "")[:64],
        }

    def _bucle(self):
        pendientes = []
        while not self._parar.is_set() or not self._cola.empty():
            try:
                pendientes.append(self._cola.get(timeout=self._intervalo))
            except queue.Empty:
                pass
            if len(pendientes) >= self._lote or (pendientes and self._cola.empty()):
                self._enviar_lote(pendientes)
                pendientes = []
        if pendientes:
            self._enviar_lote(pendientes)

    def _enviar_lote(self, lote: list[dict]) -> None:
        self._local.enviando = True
        try:
            self._enviar(lote)
        except Exception:
            # Un log jamás puede cambiar el resultado de la operación que lo produjo.
            pass
        finally:
            self._local.enviando = False

    def close(self):
        self._parar.set()
        if self._hilo.is_alive() and threading.current_thread() is not self._hilo:
            self._hilo.join(timeout=3.0)
        super().close()
