"""RNF-07 (P-A05 en su parte de dominio), Matriz §6.3, LLM06: topes, herramientas acotadas y sin poder de aprobar.

P-S06 (parcial): ninguna herramienta aprueba, envía, paga ni borra. Falta el límite de monto (T-05 sin endpoint, DT-17).
"""
import inspect
from datetime import datetime, timedelta, timezone

import pytest

from ms_agentes.dominio.controlador import ControlDeEjecucion
from ms_agentes.dominio.errores import BorradorYaCreado, ConsultaFueraDeLimites, HerramientaNoPermitida, LimiteExcedido
from ms_agentes.dominio.herramientas import HERRAMIENTAS_POR_AGENTE, HerramientasDeAlerta
from ms_agentes.dominio.modelos import ContextoDeAlerta, Repuesto, Riesgo
from tests.puertos import puertos_de

AHORA = datetime(2026, 10, 25, 14, 0, tzinfo=timezone.utc)
CTX = ContextoDeAlerta(pyme_id=1, maquina_id=7, alerta_id=42)


class Falso:
    def __init__(self):
        self.visto = []

    def leer(self, *a):
        self.visto.append(("leer", a)); return []

    def consultar(self, *a):
        self.visto.append(("consultar", a)); return Riesgo(valor=0.8, umbral=0.7)

    def buscar(self, *a):
        self.visto.append(("buscar", a)); return [Repuesto(id=5, nombre="Rodamiento 6205-2RS", precio=1250.0)]

    def crear(self, *a):
        self.visto.append(("crear", a)); return "B-1"


@pytest.fixture
def f():
    return Falso()


@pytest.fixture
def h(f):
    return puertos_de(f, ahora=lambda: AHORA).para(CTX)


# ---- topes de ejecución
def test_el_paso_11_excede_el_tope():
    c = ControlDeEjecucion()
    for _ in range(10):
        c.registrar_paso()
    with pytest.raises(LimiteExcedido, match="10 pasos"):
        c.registrar_paso()


def test_el_tiempo_excede_el_tope_a_los_60_s():
    t = [0.0]
    c = ControlDeEjecucion(reloj=lambda: t[0])
    t[0] = 60.0
    c.registrar_paso()  # exactamente 60 s todavía cabe
    t[0] = 60.5
    with pytest.raises(LimiteExcedido, match="60 s"):
        c.registrar_paso()


def test_los_tokens_exceden_el_tope():
    c = ControlDeEjecucion(max_tokens=100)
    c.registrar_tokens(100)
    with pytest.raises(LimiteExcedido, match="tokens"):
        c.registrar_tokens(1)


# ---- permisos por agente (Matriz §2.2)
@pytest.mark.parametrize("agente,herramienta,llamar", [
    ("AG-01", "T-01", lambda h, a: h.t01_leer_lecturas(a)),
    ("AG-02", "T-02", lambda h, a: h.t02_consultar_riesgo(a)),
    ("AG-02", "T-05", lambda h, a: h.t05_crear_borrador_orden(a, 5, 1)),
    ("AG-03", "T-01", lambda h, a: h.t01_leer_lecturas(a)),
    ("AG-03", "T-05", lambda h, a: h.t05_crear_borrador_orden(a, 5, 1)),
    ("AG-04", "T-03", lambda h, a: h.t03_leer_historial_paros(a)),
    ("AG-04", "T-01", lambda h, a: h.t01_leer_lecturas(a)),
    ("AG-99", "T-04", lambda h, a: h.t04_buscar_repuesto(a, "x")),
])
def test_un_agente_no_usa_herramientas_ajenas(h, f, agente, herramienta, llamar):
    with pytest.raises(HerramientaNoPermitida):
        llamar(h, agente)
    assert f.visto == []  # ni siquiera llegó al servicio


def test_cada_agente_usa_las_suyas(h):
    assert h.t01_leer_lecturas("AG-02") == [] and h.t02_consultar_riesgo("AG-03").valor == 0.8
    assert h.t03_leer_historial_paros("AG-03") == [] and h.t04_buscar_repuesto("AG-04", "rodamiento")[0].id == 5
    assert HERRAMIENTAS_POR_AGENTE["AG-01"] == frozenset()


# ---- límites de cada herramienta (Matriz §6.3)
def test_t01_solo_pide_la_maquina_y_pyme_de_la_alerta_con_ventana_acotada(h, f):
    h.t01_leer_lecturas("AG-02", timedelta(days=30))
    assert f.visto == [("leer", (1, 7, AHORA - timedelta(days=30), AHORA))]
    for mala in (timedelta(days=31), timedelta(0), timedelta(days=-1)):
        with pytest.raises(ConsultaFueraDeLimites):
            h.t01_leer_lecturas("AG-02", mala)


def test_t03_limita_el_historial_a_12_meses(h):
    h.t03_leer_historial_paros("AG-03", timedelta(days=365))
    with pytest.raises(ConsultaFueraDeLimites):
        h.t03_leer_historial_paros("AG-03", timedelta(days=366))


def test_ninguna_herramienta_acepta_pyme_maquina_o_alerta_del_modelo():
    """El modelo no puede apuntar a otra PYME o máquina: esos datos no son parámetros (BOLA / LLM06)."""
    for nombre, metodo in inspect.getmembers(HerramientasDeAlerta, inspect.isfunction):
        if nombre.startswith("t0"):
            assert not {"pyme_id", "maquina_id", "alerta_id", "contexto"} & set(inspect.signature(metodo).parameters), nombre


def test_t05_crea_un_solo_borrador_por_alerta(h, f):
    assert h.t05_crear_borrador_orden("AG-04", 5, 2) == "B-1"
    assert f.visto == [("crear", (1, 42, 5, 2))]
    with pytest.raises(BorradorYaCreado):
        h.t05_crear_borrador_orden("AG-04", 5, 1)


@pytest.mark.parametrize("cantidad", [0, -1, 1000])
def test_t05_rechaza_cantidades_fuera_de_rango(h, cantidad):
    with pytest.raises(ConsultaFueraDeLimites):
        h.t05_crear_borrador_orden("AG-04", 5, cantidad)


def test_no_existe_ninguna_herramienta_que_apruebe_envie_pague_o_borre():
    """LLM06: ni en el dominio ni en los puertos hay una operación con poder de decisión."""
    from ms_agentes.puertos import salida
    prohibidas = ("aprob", "enviar", "pagar", "borrar", "elimin", "editar", "rechaz")
    nombres = [n for n, _ in inspect.getmembers(HerramientasDeAlerta, inspect.isfunction) if not n.startswith("_")]
    for clase in (salida.CreadorDeBorradores, salida.BuscadorDeRepuestos):
        nombres += [n for n in dir(clase) if not n.startswith("_")]
    assert not [n for n in nombres if any(p in n.lower() for p in prohibidas)], nombres


def test_la_prueba_anterior_si_detecta_una_herramienta_peligrosa():
    """Control negativo: si alguien añade `aprobar_orden`, la prueba de arriba debe verla."""
    class Maliciosa(HerramientasDeAlerta):
        def t06_aprobar_orden(self, agente):  # noqa
            ...
    nombres = [n for n, _ in inspect.getmembers(Maliciosa, inspect.isfunction) if not n.startswith("_")]
    assert [n for n in nombres if "aprob" in n.lower()] == ["t06_aprobar_orden"]


def test_contar_tokens_no_cuenta_como_paso_pero_si_vigila_sus_topes():
    c = ControlDeEjecucion(max_pasos=2, max_tokens=100)
    c.registrar_paso()
    c.registrar_tokens(60)
    assert c.pasos == 1 and c.tokens == 60
    with pytest.raises(LimiteExcedido, match="tokens"):
        c.registrar_tokens(41)


def test_el_control_informa_lo_que_queda_de_tiempo_y_de_tokens():
    """DT-60: cada llamada al modelo se acota con el presupuesto restante, no con un tope fijo."""
    from ms_agentes.dominio.controlador import ControlDeEjecucion
    t = [100.0]
    control = ControlDeEjecucion(max_segundos=60, max_tokens=1000, reloj=lambda: t[0])
    assert (control.segundos_restantes(), control.tokens_restantes()) == (60, 1000)
    t[0] = 145.0
    control.registrar_tokens(400)
    assert (control.segundos_restantes(), control.tokens_restantes()) == (15, 600)
    t[0] = 400.0
    assert control.segundos_restantes() == 0  # nunca negativo


def test_los_mismos_puertos_dan_herramientas_independientes_por_alerta(f):
    """DT-79: un solo `PuertosDeHerramientas` sirve a todas las alertas; el tope de un borrador es por alerta, no por proceso."""
    import dataclasses
    puertos = puertos_de(f, ahora=lambda: AHORA)
    with pytest.raises(dataclasses.FrozenInstanceError):
        puertos.borradores = f  # type: ignore[misc]
    primera = puertos.para(CTX)
    otra = puertos.para(ContextoDeAlerta(pyme_id=1, maquina_id=7, alerta_id=43))
    assert primera.t05_crear_borrador_orden("AG-04", 5, 1) == "B-1"
    assert otra.t05_crear_borrador_orden("AG-04", 5, 1) == "B-1"  # la otra alerta conserva su propio tope
    with pytest.raises(BorradorYaCreado):
        primera.t05_crear_borrador_orden("AG-04", 5, 1)
