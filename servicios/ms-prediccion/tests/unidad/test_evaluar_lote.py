"""RF-06 / ADR 0014: el lote evalúa varias máquinas con un solo puerto público.

Los dobles de esta suite pasan los mismos puertos que los adaptadores reales: si el
lote empieza a depender de HTTP, de C-03 o de C-04, estas pruebas dejan de compilar.
"""
import json
import logging
from datetime import datetime, timedelta, timezone

from ms_prediccion.adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria
from ms_prediccion.dominio.casos_de_uso import EvaluarLote, EvaluarMaquina
from ms_prediccion.dominio.modelos import LecturaResumen, MaquinaAEvaluar

AHORA = datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc)


class Lecturas:
    def __init__(self, ids):
        self.ids = set(ids)
        self.pedidas = []

    def recientes(self, pyme, maquina, desde, hasta):
        self.pedidas.append((pyme, maquina, desde, hasta))
        return [LecturaResumen(id=f"L-{i}", marca_de_tiempo=AHORA, valores={"vibracion_mm_s": 7.8})
                for i in self.ids]


class Modelo:
    def __init__(self, valores):
        self.valores = valores

    def puntuar(self, lecturas):
        return self.valores.pop(0) if lecturas else 0.0


class Alertas:
    def __init__(self):
        self.creadas = []

    def crear(self, puntaje):
        self.creadas.append(puntaje)
        return len(self.creadas)  # el id que devuelve C-03 en la respuesta 201


class Diagnosticos:
    def __init__(self):
        self.pedidos = []

    def solicitar(self, *, pyme_id, maquina_id, alerta_id):
        self.pedidos.append((pyme_id, maquina_id, alerta_id))
        return f"traza-{alerta_id}"


def construir(valores, ids=(1,), diagnosticos=None, ahora=AHORA):
    lecturas, alertas, almacen = Lecturas(ids), Alertas(), AlmacenEnMemoria()
    evaluar = EvaluarMaquina(lecturas, Modelo(valores), alertas, almacen, ahora=lambda: ahora)
    lote = EvaluarLote(evaluar, diagnosticos, ahora=lambda: ahora)
    return lote, lecturas, alertas, almacen


def test_un_resultado_por_maquina_con_nivel_y_un_diagnostico_por_alerta():
    diagnosticos = Diagnosticos()
    lote, _, alertas, almacen = construir([1.0, 0.2], ids=(1, 2), diagnosticos=diagnosticos)

    resultados = lote.evaluar([MaquinaAEvaluar(pyme_id=1, maquina_id=7, umbral=0.7),
                               MaquinaAEvaluar(pyme_id=1, maquina_id=8, umbral=0.7)])

    assert [(r.maquina_id, r.puntaje, r.nivel, r.alerta_creada_id) for r in resultados] == [
        (7, 1.0, "alto", 1), (8, 0.2, "bajo", None)]
    assert [(r.pyme_id, r.umbral, r.sin_evidencia) for r in resultados] == [(1, 0.7, False)] * 2
    assert len({r.id for r in resultados}) == 2
    assert diagnosticos.pedidos == [(1, 7, 1)]
    assert [r.alerta_creada_id for r in resultados if r.alerta_creada_id is not None] == [p.alerta_creada_id for p in alertas.creadas]
    assert almacen.obtener(1, 8).valor == 0.2


class Registro:
    def __init__(self):
        self.registrados = []

    def registrar(self, resultado):
        self.registrados.append(resultado)


def test_cada_resultado_deja_un_registro_auditable():
    """ADR 0055 / WP-04: la predicción debe poder reconstruirse después del lote."""
    registro = Registro()
    lecturas, alertas, almacen = Lecturas((1,)), Alertas(), AlmacenEnMemoria()
    evaluar = EvaluarMaquina(lecturas, Modelo([1.0]), alertas, almacen, ahora=lambda: AHORA)
    lote = EvaluarLote(evaluar, None, ahora=lambda: AHORA, registro=registro)

    resultados = lote.evaluar([MaquinaAEvaluar(pyme_id=1, maquina_id=7, umbral=0.7)])

    assert registro.registrados == resultados
    assert registro.registrados[0].id.startswith("R-1-7-")


def test_repetir_el_lote_en_la_misma_ventana_no_crea_otra_alerta_ni_otro_diagnostico():
    diagnosticos = Diagnosticos()
    lote, _, alertas, _ = construir([1.0, 9.0], diagnosticos=diagnosticos)
    maquina = MaquinaAEvaluar(pyme_id=1, maquina_id=7, umbral=0.7)

    primero = lote.evaluar([maquina])[0]
    segundo = lote.evaluar([maquina], ahora=AHORA + timedelta(minutes=15))[0]
    tercero = lote.evaluar([maquina], ahora=AHORA + timedelta(hours=6))[0]

    assert segundo is primero and tercero is not primero
    assert len(alertas.creadas) == 2
    assert diagnosticos.pedidos == [(1, 7, 1), (1, 7, 2)]


def test_un_diagnostico_caido_no_rompe_el_lote_y_deja_traza(caplog):
    caplog.set_level(logging.WARNING, logger="seguridad")

    class DiagnosticosCaidos:
        def solicitar(self, **_):
            raise RuntimeError("C-04 no responde")

    lote, _, alertas, _ = construir([1.0, 0.8], diagnosticos=DiagnosticosCaidos())
    maquinas = [MaquinaAEvaluar(pyme_id=1, maquina_id=7, umbral=0.7),
                MaquinaAEvaluar(pyme_id=1, maquina_id=8, umbral=0.7)]

    resultados = lote.evaluar(maquinas)

    assert [r.maquina_id for r in resultados] == [7, 8]
    assert len(alertas.creadas) == 2 and [r.diagnostico_id for r in resultados] == [None, None]
    eventos = [json.loads(r.getMessage()) for r in caplog.records if r.name == "seguridad"]
    assert [e["evento"] for e in eventos] == ["diagnostico_no_solicitado"] * 2
    assert eventos[0]["alerta_id"] == 1 and eventos[0]["motivo"] == "error_de_red"
    assert "C-04 no responde" not in caplog.text


def test_una_maquina_sin_evidencia_no_produce_resultado_ni_diagnostico():
    """Modo Básico: sin Lecturas no hay Puntaje, así que no hay fila que registrar ni Alerta que diagnosticar."""
    diagnosticos = Diagnosticos()
    lote, _, alertas, _ = construir([9.0], ids=(), diagnosticos=diagnosticos)

    resultados = lote.evaluar([MaquinaAEvaluar(pyme_id=1, maquina_id=7, umbral=0.7)])

    assert resultados == []
    assert alertas.creadas == [] and diagnosticos.pedidos == []


def test_una_maquina_con_error_no_aborta_el_lote_y_deja_traza(caplog):
    """DT-95: un fallo de C-06 en una máquina no puede tumbar el lote entero."""
    caplog.set_level(logging.WARNING, logger="seguridad")

    class LecturasPorMaquina(Lecturas):
        def recientes(self, pyme, maquina, desde, hasta):
            if maquina == 8:
                raise RuntimeError("C-06 caído con token-secreto")
            return super().recientes(pyme, maquina, desde, hasta)

    evaluar = EvaluarMaquina(LecturasPorMaquina((1,)), Modelo([1.0, 0.2]), Alertas(),
                             AlmacenEnMemoria(), ahora=lambda: AHORA)
    lote = EvaluarLote(evaluar, Diagnosticos(), ahora=lambda: AHORA)

    resultados = lote.evaluar([MaquinaAEvaluar(pyme_id=1, maquina_id=m, umbral=0.7) for m in (7, 8, 9)])

    assert [r.maquina_id for r in resultados] == [7, 9]
    eventos = [json.loads(r.getMessage()) for r in caplog.records if r.name == "seguridad"]
    assert eventos == [{"evento": "maquina_no_evaluada", "motivo": "RuntimeError",
                        "pyme_id": 1, "maquina_id": 8}]
    assert "token-secreto" not in caplog.text


def test_la_cache_se_poda_al_cambiar_de_ventana():
    """DT-95: `_evaluadas` no puede crecer sin límite en un proceso largo; lo viejo no se reutiliza."""
    lote, _, _, _ = construir([1.0] * 4)
    maquina = MaquinaAEvaluar(pyme_id=1, maquina_id=7, umbral=0.7)

    for horas in (0, 6, 12, 18):
        lote.evaluar([maquina], ahora=AHORA + timedelta(hours=horas))

    assert len(lote._evaluadas) == 1


class RelojQueAvanza:
    def __init__(self):
        self.t = 0

    def __call__(self):
        self.t += 50
        return self.t


def test_el_lote_respeta_su_presupuesto(caplog):
    """DT-95: un lote lento no debe quedarse horas; lo pendiente se declara."""
    caplog.set_level(logging.WARNING, logger="seguridad")
    evaluar = EvaluarMaquina(Lecturas((1,)), Modelo([1.0] * 3), Alertas(),
                             AlmacenEnMemoria(), ahora=lambda: AHORA)
    lote = EvaluarLote(evaluar, Diagnosticos(), ahora=lambda: AHORA, presupuesto_s=120, reloj=RelojQueAvanza())

    resultados = lote.evaluar([MaquinaAEvaluar(pyme_id=1, maquina_id=m, umbral=0.7) for m in (7, 8, 9)])

    assert len(resultados) == 2
    eventos = [json.loads(r.getMessage()) for r in caplog.records if r.name == "seguridad"]
    assert eventos == [{"evento": "lote_interrumpido", "evaluadas": 2, "pendientes": 1}]


def test_el_lote_de_produccion_no_lleva_el_cliente_directo_de_c04(monkeypatch):
    """DT-117: C-05 no tiene la privada de SA-01; el diagnóstico llega por el outbox de C-03 (ADR 0061), no por esta petición."""
    from ms_prediccion.arranque.principal import construir_evaluador_de_lote
    lote = construir_evaluador_de_lote(evaluar=object(), registro=object())
    assert lote._diagnosticos is None


def test_sin_solicitador_el_lote_crea_la_alerta_y_no_registra_un_fallo_falso(caplog):
    caplog.set_level(logging.WARNING, logger="seguridad")
    lote, _, alertas, _ = construir([1.0], diagnosticos=None)
    resultados = lote.evaluar([MaquinaAEvaluar(pyme_id=1, maquina_id=7, umbral=0.7)])
    assert len(alertas.creadas) == 1 and resultados[0].diagnostico_id is None
    assert [r for r in caplog.records if r.name == "seguridad"] == []
