"""Ola 5: el worker recupera la fila durable y la libera si el grafo falla."""
import pytest

from ms_agentes.arranque.principal import agentes_habilitados
from ms_agentes.arranque.recuperador import Recuperador
from tests.integracion.test_grafo import Modelo, Mundo
from tests.unidad.test_persistencia_del_diagnostico import armar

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


def test_con_el_interruptor_apagado_no_reclama_ni_ejecuta():
    """DT-120: el outbox es el camino de producción; apagar no puede gastar intentos ni llamar al modelo."""
    ejecutado = []
    outbox = OutboxFalso(FILA)
    habilitado = [False]
    worker = Recuperador(outbox, lambda c, t: ejecutado.append(c), habilitado=lambda: habilitado[0])

    assert worker.correr_una() is False
    assert outbox.llamadas == 0 and ejecutado == []

    habilitado[0] = True  # se lee en cada vuelta: sin reiniciar
    assert worker.correr_una() is True
    assert len(ejecutado) == 1


@pytest.mark.parametrize("contenido", [None, "", "quizá"])
def test_interruptor_con_archivo_ausente_vacio_o_ilegible_queda_apagado(tmp_path, monkeypatch, contenido):
    """DT-120: ante la duda, apagado. Solo un sí explícito enciende los agentes."""
    ruta = tmp_path / "agentes_habilitados"
    if contenido is not None:
        ruta.write_text(contenido)
    monkeypatch.setenv("AGENTES_HABILITADOS_FILE", str(ruta))

    assert agentes_habilitados() is False


def test_interruptor_encendido_solo_con_un_si_explicito(tmp_path, monkeypatch):
    ruta = tmp_path / "agentes_habilitados"
    ruta.write_text("true\n")
    monkeypatch.setenv("AGENTES_HABILITADOS_FILE", str(ruta))

    assert agentes_habilitados() is True


def test_si_el_resultado_no_se_guarda_la_fila_vuelve_al_outbox():
    """DT-123: sin esto la fila se reclama otra vez al vencer el lease, sin pasar por el tope de intentos."""
    class RegistroQueFalla:
        def guardar(self, **_):
            raise OSError("C-03 no responde")

        def informar_etapa(self, **_):
            pass

    outbox = OutboxFalso({**FILA, "pyme_id": 1, "maquina_id": 7, "alerta_id": 42})
    Recuperador(outbox, armar(Mundo(), Modelo(), RegistroQueFalla())).correr_una()

    assert outbox.liberados == [(7, "l1")]
