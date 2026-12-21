"""Ola 5 / ADR 0048 enmendada: recupera diagnósticos que quedaron En proceso tras un reinicio.

La fila durable vive en C-03; este worker solo reclama con lease y ejecuta el mismo caso de uso
que la petición síncrona. Si falla, libera la fila para que se reintente con espera.
"""
import logging
import time

from ms_agentes.dominio.modelos import ContextoDeAlerta

registro = logging.getLogger("seguridad")


class Recuperador:
    def __init__(self, outbox, ejecutar, *, habilitado=lambda: True, intervalo_s: float = 10.0):
        self._outbox, self._ejecutar, self._intervalo = outbox, ejecutar, intervalo_s
        self._habilitado = habilitado

    def correr_una(self) -> bool:
        if not self._habilitado():  # DT-120: antes de reclamar, para no gastar intentos ni llamar al modelo
            return False
        fila = self._outbox.reclamar()
        if not fila:
            return False
        try:
            contexto = ContextoDeAlerta(
                pyme_id=fila["pyme_id"], maquina_id=fila["maquina_id"], alerta_id=fila["alerta_id"])
            persistido = getattr(self._ejecutar(contexto, fila.get("traza_id") or None), "persistido", True)
        except Exception:
            registro.exception("outbox_recuperacion_fallida", extra={"diagnostico_id": fila["diagnostico_id"]})
            persistido = False
        if not persistido:
            # No se pierde la fila: vuelve al outbox con espera en C-03, que aplica el tope de intentos (DT-123).
            self._outbox.liberar(fila["diagnostico_id"], fila["lease"])
        return True

    def bucle(self, detener=None) -> None:
        while detener is None or not detener.is_set():
            try:
                self.correr_una()
            except Exception:
                registro.exception("outbox_worker_fallido")
            if detener is None:
                time.sleep(self._intervalo)
            elif detener.wait(self._intervalo):
                break
