"""T-06 / AG-05 (ADR 0030, 0031): conocimiento de máquina desde el catálogo semilla.

Solo el agente de conocimiento puede usar la herramienta; la PYME la fija el contexto;
sin ficha aprobada no se inventa marca/modelo y el diagnóstico sigue siendo válido.
"""
import pytest

from ms_agentes.adaptadores.salida.catalogo_semilla import BuscadorFuenteVerificada
from ms_agentes.dominio.errores import HerramientaNoPermitida
from ms_agentes.dominio.herramientas import PuertosDeHerramientas
from ms_agentes.dominio.modelos import ContextoDeAlerta, MetadatosDeMaquina


@pytest.fixture
def fabrica():
    from tests.contrato.conftest import FabricaMemoria
    return FabricaMemoria()


@pytest.fixture
def contexto():
    return ContextoDeAlerta(pyme_id=1, maquina_id=7, alerta_id=42,
                            metadatos=MetadatosDeMaquina(marca="Haas", modelo="VF-2", numero_serie="SER-SECRETO"))


def test_t06_devuelve_la_ficha_aprobada_del_catalogo(fabrica, contexto):
    herramientas = PuertosDeHerramientas(fabrica.lecturas(), fabrica.riesgo(), fabrica.paros(),
                                       fabrica.repuestos(), fabrica.borradores(), fichas=fabrica.fichas()).para(contexto)
    ficha = herramientas.t06_consultar_ficha("AG-05")
    assert ficha.marca == "Haas" and ficha.modelo == "VF-2"
    assert [c.nombre for c in ficha.componentes] == ["Husillo"]
    assert "SER-SECRETO" not in ficha.model_dump_json()


def test_solo_ag05_puede_usar_t06(fabrica, contexto):
    herramientas = PuertosDeHerramientas(fabrica.lecturas(), fabrica.riesgo(), fabrica.paros(),
                                       fabrica.repuestos(), fabrica.borradores(), fichas=fabrica.fichas()).para(contexto)
    with pytest.raises(HerramientaNoPermitida):
        herramientas.t06_consultar_ficha("AG-03")


def test_sin_metadatos_o_sin_ficha_no_se_inventa_nada(fabrica):
    contexto = ContextoDeAlerta(pyme_id=1, maquina_id=7, alerta_id=42)
    herramientas = PuertosDeHerramientas(fabrica.lecturas(), fabrica.riesgo(), fabrica.paros(),
                                       fabrica.repuestos(), fabrica.borradores(), fichas=fabrica.fichas()).para(contexto)
    assert herramientas.t06_consultar_ficha("AG-05") is None


def test_fuente_verificada_es_stub_documentado():
    with pytest.raises(NotImplementedError, match="post-MVP"):
        BuscadorFuenteVerificada().buscar("Haas", "VF-2", 1)
