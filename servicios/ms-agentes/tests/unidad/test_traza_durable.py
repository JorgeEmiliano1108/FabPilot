"""RNF-06 / ADR 0026: toda ejecución deja una traza enmascarada aunque falle el destino externo."""
from datetime import datetime, timezone

from ms_agentes.adaptadores.salida.trazas import TrazadorConRespaldo
from ms_agentes.dominio.casos_de_uso import EjecutarDiagnostico
from ms_agentes.dominio.herramientas import HerramientasDeAlerta
from ms_agentes.dominio.modelos import ContextoDeAlerta, EstadoDiagnostico

CTX = ContextoDeAlerta(pyme_id=1, maquina_id=7, alerta_id=42)
AHORA = datetime(2026, 10, 25, 14, 0, tzinfo=timezone.utc)


class Mundo:
    """Doble unitario: verifica los puertos LectorDeLecturas, ConsultorDeRiesgo y CreadorDeBorradores (tests/contrato/)."""
    def leer(self, *a):
        return []

    def consultar(self, *a):
        return None

    def buscar(self, *a):
        return []

    def crear(self, *a):
        raise AssertionError("no se crea borrador sin evidencia")


class ModeloRoto:
    """Doble unitario: verifica el puerto ModeloDeLenguaje (tests/contrato/) con fallo del proveedor."""
    tokens_ultima_llamada = 0

    def diagnosticar(self, contexto):
        raise RuntimeError("proveedor caído")

    def elegir_repuesto(self, contexto, candidatos):
        return None


class ExternoRoto:
    """Doble unitario: verifica el puerto Trazador (tests/contrato/) con fallo remoto."""
    def registrar(self, traza):
        raise RuntimeError("LangSmith no responde")


def test_la_traza_local_existe_si_falla_el_destino_externo():
    locales = []
    trazador = TrazadorConRespaldo(ExternoRoto(), registro_local=locales.append)
    caso = EjecutarDiagnostico(
        object(), trazador,
        lambda ctx: HerramientasDeAlerta(ctx, Mundo(), Mundo(), Mundo(), Mundo(), Mundo(), ahora=lambda: AHORA),
    )
    # El ejecutor falla antes de devolver; la traza se escribe igual (mejor esfuerzo del caso de uso).
    class EjecutorRoto:
        """Doble unitario: verifica el puerto EjecutorDeGrafo (tests/contrato/) con fallo del grafo."""
        def ejecutar(self, *a):
            raise RuntimeError("grafo roto")

    caso._ejecutor = EjecutorRoto()
    r = caso(CTX)
    assert r.diagnostico.estado is EstadoDiagnostico.INCOMPLETO
    assert len(locales) == 1
    assert locales[0]["traza_id"] == r.traza_id and locales[0]["estado"] == "incompleto"


def test_la_traza_local_va_antes_que_el_destino_externo():
    orden = []
    trazador = TrazadorConRespaldo(
        type("Externo", (), {"registrar": lambda self, t: orden.append("externo")})(),
        registro_local=lambda t: orden.append("local"),
    )
    trazador.registrar({"traza_id": "t-1"})
    assert orden == ["local", "externo"]


def test_un_fallo_externo_no_tira_la_ejecucion():
    trazador = TrazadorConRespaldo(ExternoRoto(), registro_local=lambda t: None)
    trazador.registrar({"traza_id": "t-2"})  # no debe propagar
