"""Suites de contrato de los puertos de salida de C-04 (TL-2, SICP §2.1.3). Mismo patrón que ms-telemetria y ms-prediccion.

Cada suite se ejecuta contra los adaptadores de su fixture: el de memoria y los reales. Los reales HTTP (T-01 → C-06,
T-02 → C-05) son los clientes de producción frente a un C-06 / C-05 falso (httpx.MockTransport) que reproduce la API
publicada pero no se valida contra su OpenAPI: si C-06 o C-05 cambian, hay que actualizar el falso a mano.

Todos los adaptadores de salida están implementados (D-05 cerrada con Qwen3-4B, ADR 0026); el centinela
`ModeloNoConfigurado` queda fuera de la suite de contrato porque falla a propósito.
"""
import json
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import jwt
import pytest

from ms_agentes.adaptadores.salida.clientes_http import ClienteNucleo, ClientePrediccion, ClienteTelemetria
from ms_agentes.adaptadores.salida.modelo_qwen3 import ModeloQwen3
from ms_agentes.adaptadores.salida.modelo_y_trazas import ModeloNoConfigurado, TrazadorEnLog, TrazadorLangSmith
from ms_agentes.dominio.modelos import LecturaResumen, ParoResumen, Repuesto, Riesgo

from tests.claves import PARES

CLAVE = PARES["SA-02"]


def _credenciales(req: httpx.Request) -> dict:
    return jwt.decode(req.headers["authorization"].split()[1], CLAVE.public_key(), algorithms=["EdDSA"], audience="fabpilot")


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


class FalsoC03:
    """API interna de C-03 para T-03/04/05 (F-5): SA-02 con su PYME y el alcance de cada herramienta (Matriz §6.2).
    Rutas que imita: /api/interno/v1/paros/ /api/interno/v1/repuestos/ /api/interno/v1/borradores/."""

    def __init__(self):
        self.paros: list[tuple[int, int, ParoResumen]] = []
        self.repuestos: list[tuple[int, Repuesto]] = []
        self.borradores: list[tuple[int, int, int, int]] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        c = _credenciales(req)
        if c["sub"] != "SA-02" or not isinstance(c.get("pyme"), int):
            return httpx.Response(403)
        ruta = req.url.path
        if ruta == "/api/interno/v1/paros/":
            if "paros:leer" not in c["scope"].split():
                return httpx.Response(403)
            q = req.url.params
            maquina, desde = int(q["maquina_id"]), datetime.fromisoformat(q["desde"])
            items = [x for p, m, x in self.paros if (p, m) == (c["pyme"], maquina) and x.inicio >= desde]
            return httpx.Response(200, json=[{"id": x.id, "inicio": x.inicio.isoformat(),
                "fin": x.fin.isoformat() if x.fin else None, "tipo": x.tipo, "causa": x.causa} for x in items])
        if ruta == "/api/interno/v1/repuestos/":
            if "repuestos:buscar" not in c["scope"].split():
                return httpx.Response(403)
            palabras = {w for w in re.findall(r"\w+", req.url.params["texto"].lower()) if len(w) >= 4}
            items = [r for p, r in self.repuestos if p == c["pyme"] and any(w in r.nombre.lower() for w in palabras)]
            return httpx.Response(200, json=[{"id": r.id, "nombre": r.nombre, "precio": str(r.precio)} for r in items])
        if ruta == "/api/interno/v1/borradores/":
            if "borradores:crear" not in c["scope"].split():
                return httpx.Response(403)
            b = json.loads(req.content)
            self.borradores.append((c["pyme"], b["alerta_id"], b["repuesto_id"], b["cantidad"]))
            return httpx.Response(201, json={"id": f"B-{len(self.borradores)}"})
        return httpx.Response(404)


class FabricaNucleo:
    """Cliente HTTP real contra un C-03 falso que reproduce la API publicada (F-5)."""
    nombre = "nucleo"

    def __init__(self):
        self._falso = FalsoC03()

    def paros(self, *sembrados):
        self._falso.paros.extend(sembrados)
        return ClienteNucleo("http://falso", CLAVE, _http(self._falso))

    def repuestos(self, *sembrados):
        self._falso.repuestos.extend(sembrados)
        return ClienteNucleo("http://falso", CLAVE, _http(self._falso))

    def borradores(self):
        return ClienteNucleo("http://falso", CLAVE, _http(self._falso))

    def borradores_creados(self):
        return [(bid, p, a, r, c, "borrador") for i, (p, a, r, c) in enumerate(self._falso.borradores, 1) for bid in (f"B-{i}",)]


class ServidorModeloFalso:
    """Servidor de inferencia compatible con /v1/chat/completions (D-05, ADR 0026)."""

    def __init__(self):
        self.llamadas: list[dict] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        cuerpo = json.loads(req.content)
        self.llamadas.append(cuerpo)
        textos = [m["content"] for m in cuerpo["messages"]]
        if any("Candidatos del catálogo:" in t for t in textos):
            crudo = next(t.split("Candidatos del catálogo:", 1)[1].strip() for t in textos if "Candidatos del catálogo:" in t)
            candidatos = json.loads(crudo)
            contenido = json.dumps({"repuesto_id": candidatos[0]["id"], "cantidad": 1}) if candidatos else "null"
        else:
            contenido = json.dumps({
                "causa_probable": "Desgaste del rodamiento del husillo",
                "ids_citados": ["L-20481"],
                "sin_evidencia_suficiente": False,
            })
        return httpx.Response(200, json={
            "choices": [{"message": {"role": "assistant", "content": contenido}}],
            "usage": {"completion_tokens": 17},
        })


class FabricaModeloQwen3:
    nombre = "qwen3"

    def __init__(self):
        self._servidor = ServidorModeloFalso()

    def modelo(self):
        return ModeloQwen3("http://ms-modelo:8080", cliente=_http(self._servidor))

    def llamadas(self):
        return list(self._servidor.llamadas)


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


@pytest.fixture(params=["memoria", "http"])
def fabrica_nucleo(request):
    return {"memoria": FabricaMemoria, "http": FabricaNucleo}[request.param]()


@pytest.fixture(params=["memoria", "qwen3"])
def fabrica_modelo(request):
    return {"memoria": FabricaMemoria, "qwen3": FabricaModeloQwen3}[request.param]()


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
