"""DT-24 / ADR 0015 / RD-3: TODA predicción deja registro auditable, con alerta o sin ella."""
from datetime import datetime, timezone

from ms_prediccion.dominio.casos_de_uso import EvaluarMaquina
from ms_prediccion.dominio.modelos import LecturaResumen, MaquinaAEvaluar


def _caso(valor, registro):
    class Lecturas:
        def recientes(self, p, m, desde, hasta, limite=5000):
            return [LecturaResumen(id="L-1", marca_de_tiempo=datetime.now(timezone.utc), valores={"v": valor})]

    class Modelo:
        def puntuar(self, lecturas):
            return valor

    class Alertas:
        def __init__(self): self.creadas = 0
        def crear(self, puntaje): self.creadas += 1

    class Almacen:
        def guardar(self, puntaje): pass
        def obtener(self, p, m): return None

    alertas = Alertas()
    caso = EvaluarMaquina(Lecturas(), Modelo(), alertas, Almacen(), registro=registro)
    return caso, alertas


def test_toda_prediccion_se_registra_incluso_sin_alerta():
    class Registro:
        def __init__(self): self.registros = []
        def registrar(self, puntaje, lecturas_ids): self.registros.append((puntaje, lecturas_ids))

    registro = Registro()
    caso, alertas = _caso(0.50, registro)             # no supera umbral 0.70
    caso(MaquinaAEvaluar(pyme_id=1, maquina_id=7, umbral=0.70))
    assert alertas.creadas == 0
    assert len(registro.registros) == 1
    _, ids = registro.registros[0]
    assert ids == ["L-1"]
