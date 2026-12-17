"""Ola 5: el worker recupera la fila durable y la libera si el grafo falla."""
from ms_agentes.arranque.recuperador import Recuperador

FILA = {
    "pendiente": True, "diagnostico_id": 7, "alerta_id": 11, "maquina_id": 3,
    "pyme_id": 1, "traza_id": "abc", "intento": 1, "lease": "l1",
}


class OutboxFalso:
    def __init__(self, fila):
        self.fila, self.liberados, self.llamadas = fila, [], 0

    def reclamar(self):
        self.llamadas += 1
        return self.fila if self.llamadas == 1 else None

    def liberar(self, diagnostico_id, lease):
        self.liberados.append((diagnostico_id, lease))


def test_correr_una_ejecuta_con_el_contexto_de_la_fila():
    ejecutado = []
    outbox = OutboxFalso(FILA)
    Recuperador(outbox, lambda contexto, traza: ejecutado.append((contexto, traza))).correr_una()
    assert len(ejecutado) == 1
    contexto, traza = ejecutado[0]
    assert (contexto.pyme_id, contexto.maquina_id, contexto.alerta_id) == (1, 3, 11)
    assert traza == "abc"
    assert outbox.liberados == []


def test_un_fallo_devuelve_la_fila_al_outbox():
    outbox = OutboxFalso(FILA)

    def fallar(_contexto, _traza):
        raise RuntimeError("reinicio del contenedor")

    Recuperador(outbox, fallar).correr_una()
    assert outbox.liberados == [(7, "l1")]


def test_sin_filas_no_ejecuta():
    ejecutado = []
    Recuperador(OutboxFalso(None), lambda c, t: ejecutado.append(c)).correr_una()
    assert ejecutado == []
