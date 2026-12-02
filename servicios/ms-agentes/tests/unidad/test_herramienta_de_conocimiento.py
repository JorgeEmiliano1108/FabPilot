"""F2.2 · T-07: solo AG-05 (Conocimiento) puede buscar, con marca y modelo de la Máquina del contexto."""
from datetime import datetime, timezone

import pytest

from ms_agentes.dominio.errores import HerramientaNoPermitida
from ms_agentes.dominio.herramientas import HerramientasDeAlerta
from ms_agentes.dominio.modelos import ContextoDeAlerta, FragmentoDeConocimiento, MetadatosDeMaquina, Repuesto, Riesgo

AHORA = datetime(2026, 10, 25, 14, 0, tzinfo=timezone.utc)
CTX = ContextoDeAlerta(pyme_id=1, maquina_id=7, alerta_id=42,
                       metadatos=MetadatosDeMaquina(marca="Haas", modelo="VF-2", numero_serie="ABC123"))
FRAGMENTO = FragmentoDeConocimiento(fragmento_id=5, documento_id=11, pagina=14, texto="Cambiar aceite cada 500 h",
                                    fuente="Manual Haas", url="https://ejemplo.mx/m.pdf", fecha_verificacion="2026-11-02")


class Falso:
    def __init__(self):
        self.visto = None

    def leer(self, *a): return []
    def consultar(self, *a): return Riesgo(valor=0.8, umbral=0.7)
    def buscar(self, *, pyme_id, marca, modelo, consulta):
        self.visto = (pyme_id, marca, modelo, consulta)
        return [FRAGMENTO]
    def crear(self, *a): return "B-1"


@pytest.fixture
def herramientas():
    conocimiento = Falso()
    h = HerramientasDeAlerta(CTX, Falso(), Falso(), Falso(), Falso(), Falso(),
                             ahora=lambda: AHORA, conocimiento=conocimiento)
    return h, conocimiento


def test_ag05_busca_con_la_marca_y_el_modelo_del_contexto(herramientas):
    h, conocimiento = herramientas
    assert h.t07_buscar_conocimiento("AG-05") == [FRAGMENTO]
    assert conocimiento.visto == (1, "Haas", "VF-2", "Haas VF-2")
    assert ("AG-05", "T-07") in h.llamadas


def test_ag03_no_puede_buscar_conocimiento(herramientas):
    h, _ = herramientas
    with pytest.raises(HerramientaNoPermitida):
        h.t07_buscar_conocimiento("AG-03")


def test_sin_marca_o_modelo_no_se_busca():
    ctx = ContextoDeAlerta(pyme_id=1, maquina_id=7, alerta_id=42)
    conocimiento = Falso()
    h = HerramientasDeAlerta(ctx, Falso(), Falso(), Falso(), Falso(), Falso(), conocimiento=conocimiento)
    assert h.t07_buscar_conocimiento("AG-05") == []
    assert conocimiento.visto is None
