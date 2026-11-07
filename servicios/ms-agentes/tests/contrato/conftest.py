"""Suites de contrato de los puertos de salida de C-04 (TL-2, SICP §2.1.3). Mismo patrón que ms-telemetria y ms-prediccion.

Cada suite se ejecuta contra los adaptadores de su fixture: el de memoria y los reales. Los reales HTTP (T-01 → C-06,
T-02 → C-05) son los clientes de producción frente a un C-06 / C-05 falso (httpx.MockTransport) que reproduce la API
publicada pero no se valida contra su OpenAPI: si C-06 o C-05 cambian, hay que actualizar el falso a mano.

Los adaptadores que aún no existen (T-03, T-04, T-05 → C-03, DT-17; modelo de lenguaje, D-05) figuran como
xfail(strict=True): al implementarlos, la prueba pasa a XPASS, que cuenta como fallo, y hay que quitar la marca.
"""
import json
import logging
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import jwt
import pytest

from ms_agentes.adaptadores.salida.clientes_http import ClientePrediccion, ClienteTelemetria, NucleoPendiente
from ms_agentes.adaptadores.salida.modelo_y_trazas import ModeloNoConfigurado, TrazadorEnLog, TrazadorLangSmith
from ms_agentes.dominio.modelos import LecturaResumen, ParoResumen, Repuesto, Riesgo

from tests.claves import PARES

CLAVE = PARES["SA-02"]
XFAIL_DT17 = pytest.mark.xfail(strict=True, reason="DT-17: faltan los endpoints de C-03 (HU-06/HU-07); NucleoPendiente lanza NotImplementedError")
XFAIL_D05 = pytest.mark.xfail(strict=True, reason="D-05: sin proveedor LLM; ModeloNoConfigurado falla a propósito")


def _credenciales(req: httpx.Request) -> dict:
    return jwt.decode(req.headers["authorization"].split()[1], CLAVE.public_key(), algorithms=["EdDSA"])


class FalsoC06:
    """GET /v1/lecturas de C-06: SA-01, SA-02 o SA-03 con `lecturas:leer` y su PYME (Matriz §6.2)."""

    def __init__(self):
        self.sembradas: list[tuple[int, int, LecturaResumen]] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        c, q = _credenciales(req), req.url.params
        pyme, maquina = int(q["pyme_id"]), int(q["maquina_id"])
        if c["sub"] not in {"SA-01", "SA-02", "SA-03"} or "lecturas:leer" not in c["scope"].split() or c["pyme"] != pyme:
            return httpx.Response(403)
        desde, hasta = datetime.fromisoformat(q["desde"]), datetime.fromisoformat(q["hasta"])
        propias = [x for p, m, x in self.sembradas if (p, m) == (pyme, maquina) and desde <= x.marca_de_tiempo < hasta]
        propias.sort(key=lambda x: x.marca_de_tiempo, reverse=True)
        return httpx.Response(200, json=[{"id": x.id, "marca_de_tiempo": x.marca_de_tiempo.isoformat(), "valores": x.valores} for x in propias])


class FalsoC05:
    """GET /v1/riesgo de C-05: solo SA-02 con `riesgo:leer` y su PYME; 404 si la máquina no tiene puntaje."""

    def __init__(self):
        self.puntajes: dict[tuple[int, int], Riesgo] = {}

    def __call__(self, req: httpx.Request) -> httpx.Response:
        c, q = _credenciales(req), req.url.params
        pyme, maquina = int(q["pyme_id"]), int(q["maquina_id"])
        if c["sub"] != "SA-02" or "riesgo:leer" not in c["scope"].split() or c["pyme"] != pyme:
            return httpx.Response(403)
        riesgo = self.puntajes.get((pyme, maquina))
        if riesgo is None:
            return httpx.Response(404, json={"detalle": "Esa máquina aún no tiene un puntaje calculado."})
        return httpx.Response(200, json={"valor": riesgo.valor, "umbral": riesgo.umbral})


def _http(falso) -> httpx.Client:
    return httpx.Client(base_url="http://falso", transport=httpx.MockTransport(falso), follow_redirects=False)


class FabricaMemoria:
    nombre = "memoria"

    def lecturas(self, *sembradas: tuple[int, int, LecturaResumen]):
        from ms_agentes.adaptadores.salida import memoria
        lector = memoria.LectorDeLecturasMemoria()
        for pyme_id, maquina_id, lectura in sembradas:
            lector.sembrar(pyme_id, maquina_id, lectura)
        return lector

    def riesgo(self, *sembrados: tuple[int, int, Riesgo]):
        from ms_agentes.adaptadores.salida import memoria
        consultor = memoria.ConsultorDeRiesgoMemoria()
        for pyme_id, maquina_id, riesgo in sembrados:
            consultor.sembrar(pyme_id, maquina_id, riesgo)
        return consultor

    def paros(self, *sembrados: tuple[int, int, ParoResumen]):
        from ms_agentes.adaptadores.salida import memoria
        lector = memoria.LectorDeHistorialParosMemoria()
        for pyme_id, maquina_id, paro in sembrados:
            lector.sembrar(pyme_id, maquina_id, paro)
        return lector

    def repuestos(self, *sembrados: tuple[int, Repuesto]):
        from ms_agentes.adaptadores.salida import memoria
        buscador = memoria.BuscadorDeRepuestosMemoria()
        for pyme_id, repuesto in sembrados:
            buscador.sembrar(pyme_id, repuesto)
        return buscador

    def borradores(self):
        from ms_agentes.adaptadores.salida import memoria
        self._borradores = memoria.CreadorDeBorradoresMemoria()
        return self._borradores

    def borradores_creados(self) -> list[tuple[str, int, int, int, int, str]]:
        return list(self._borradores.creados)

    def modelo(self):
        from ms_agentes.adaptadores.salida import memoria
        return memoria.ModeloDeLenguajeMemoria()

    def trazador(self):
        from ms_agentes.adaptadores.salida import memoria
        self._trazador = memoria.TrazadorMemoria()
        return self._trazador

    def trazas_registradas(self) -> list[dict]:
        return list(self._trazador.trazas)


class FabricaHttp:
    nombre = "http"

    def lecturas(self, *sembradas: tuple[int, int, LecturaResumen]):
        falso = FalsoC06()
        falso.sembradas.extend(sembradas)
        return ClienteTelemetria("http://falso", CLAVE, _http(falso))

    def riesgo(self, *sembrados: tuple[int, int, Riesgo]):
        falso = FalsoC05()
        falso.puntajes.update({(p, m): r for p, m, r in sembrados})
        return ClientePrediccion("http://falso", CLAVE, _http(falso))


class FabricaNucleoPendiente:
    """Los endpoints de C-03 no existen (DT-17): el adaptador real es `NucleoPendiente` y no admite siembra."""
    nombre = "nucleo-pendiente"

    def paros(self, *sembrados):
        return NucleoPendiente()

    def repuestos(self, *sembrados):
        return NucleoPendiente()

    def borradores(self):
        return NucleoPendiente()


class FabricaModeloNoConfigurado:
    nombre = "no-configurado"

    def modelo(self):
        return ModeloNoConfigurado()


class FabricaTrazadorLog:
    nombre = "log"

    def __init__(self, caplog):
        self._caplog = caplog
        caplog.set_level(logging.INFO, logger="trazas")

    def trazador(self):
        return TrazadorEnLog()

    def trazas_registradas(self) -> list[dict]:
        return [json.loads(r.getMessage()) for r in self._caplog.records if r.name == "trazas"]


class FabricaTrazadorLangSmith:
    nombre = "langsmith"

    def trazador(self):
        self._ejecuciones: list[dict] = []
        ejecuciones = self._ejecuciones

        class ClienteFalso:
            def create_run(self, **kw):
                ejecuciones.append(kw)

        return TrazadorLangSmith(ClienteFalso())

    def trazas_registradas(self) -> list[dict]:
        return [{**kw["inputs"], **kw["outputs"]} for kw in self._ejecuciones]


@pytest.fixture(params=["memoria", "http"])
def fabrica_servicios(request):
    return {"memoria": FabricaMemoria, "http": FabricaHttp}[request.param]()


@pytest.fixture(params=["memoria", pytest.param("nucleo", marks=XFAIL_DT17)])
def fabrica_nucleo(request):
    return {"memoria": FabricaMemoria, "nucleo": FabricaNucleoPendiente}[request.param]()


@pytest.fixture(params=["memoria", pytest.param("no_configurado", marks=XFAIL_D05)])
def fabrica_modelo(request):
    return {"memoria": FabricaMemoria, "no_configurado": FabricaModeloNoConfigurado}[request.param]()


@pytest.fixture(params=["memoria", "log", "langsmith"])
def fabrica_trazador(request, caplog):
    if request.param == "log":
        return FabricaTrazadorLog(caplog)
    return {"memoria": FabricaMemoria, "langsmith": FabricaTrazadorLangSmith}[request.param]()


@pytest.fixture
def ahora() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0) - timedelta(hours=1)


def lectura(id_: int, marca: datetime, **valores: float) -> LecturaResumen:
    return LecturaResumen(id=f"L-{id_}", marca_de_tiempo=marca, valores=valores or {"vibracion_mm_s": 7.8})


def paro(id_: int, inicio: datetime, causa: str = "Ruido en husillo") -> ParoResumen:
    return ParoResumen(id=f"P-{id_}", inicio=inicio, fin=inicio + timedelta(hours=2), tipo="no_planificado", causa=causa)


def traza(**extra) -> dict:
    return {"traza_id": uuid.uuid4().hex, "pyme_id": 1, "maquina_id": 7, "alerta_id": 42, "estado": "completo", "pasos": 7, **extra}
