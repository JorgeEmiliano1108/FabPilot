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

from ms_agentes.adaptadores.salida.clientes_http import ClienteNucleo, ClientePrediccion, ClienteTelemetria
from ms_agentes.adaptadores.salida.modelo_nim import ModeloNim
from ms_agentes.adaptadores.salida.modelo_y_trazas import TrazadorEnLog, TrazadorLangSmith
from ms_agentes.dominio.modelos import LecturaResumen, ParoResumen, Repuesto, Riesgo

from tests.claves import PARES
from tests.contrato_openapi import DISCREPANCIAS, FalsoVerificado, contrato_de

CLAVE = PARES["SA-02"]
XFAIL_DT17 = pytest.mark.xfail(strict=True, reason="DT-17: faltan los endpoints de C-03 (HU-06/HU-07); NucleoPendiente lanza NotImplementedError")
XFAIL_D05 = pytest.mark.xfail(strict=True, reason="D-05: sin proveedor LLM; ModeloNoConfigurado falla a propósito")


def _credenciales(req: httpx.Request) -> dict:
    return jwt.decode(req.headers["authorization"].split()[1], CLAVE.public_key(), algorithms=["EdDSA"], options={"verify_aud": False})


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
            return httpx.Response(404, json={"type": "about:blank", "title": "Not Found", "status": 404, "detail": "Esa máquina aún no tiene un puntaje calculado."})
        return httpx.Response(200, json={"valor": riesgo.valor, "umbral": riesgo.umbral, "calculado_en": datetime.now(timezone.utc).isoformat()})  # DT-30: el contrato lo exige


def _http(falso, contrato: str) -> httpx.Client:
    """DT-30: cada llamada al falso se verifica contra el OpenAPI de `docs/contratos/<contrato>` (CONTRATOS_DIR, montado por el harness)."""
    return httpx.Client(base_url="http://falso", transport=httpx.MockTransport(FalsoVerificado(falso, contrato_de(contrato))), follow_redirects=False)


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

    def fichas(self):
        from ms_agentes.dominio.modelos import ComponenteDeFicha, FichaTecnica

        class Fichas:
            def buscar(self, marca, modelo, pyme_id):
                if pyme_id != 1:
                    return None
                return FichaTecnica(
                    id=12, marca=marca, modelo=modelo,
                    componentes=[ComponenteDeFicha(id=7, nombre="Husillo", tipo="mecanico")],
                    fuentes=[{"fuente": "Manual fabricante", "url_oficial": "https://ejemplo.mx", "fecha_verificacion": "2026-11-23"}],
                    uso_previsto="Mecanizado de acero",
                    mantenimiento=[{"tarea": "Cambio de aceite", "como": "Drenar y cargar", "cada_cuanto": "6 meses",
                                    "meses": 6, "fuente": "Manual fabricante"}],
                    markdown="# Ficha de modelo\n\nUso previsto: mecanizado de acero.",
                )
        return Fichas()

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
        return ClienteTelemetria("http://falso", CLAVE, _http(falso, "ms-telemetria.openapi.json"))

    def riesgo(self, *sembrados: tuple[int, int, Riesgo]):
        falso = FalsoC05()
        falso.puntajes.update({(p, m): r for p, m, r in sembrados})
        return ClientePrediccion("http://falso", CLAVE, _http(falso, "ms-prediccion.openapi.json"))


class FalsoC03:
    """API interna de C-03 (T-03/T-04/T-05): SA-02 con la PYME del token.

    Reproduce el contrato publicado: filtro por PYME y máquina, búsqueda por palabras,
    y creación de borradores siempre en estado «borrador» (nunca aprueba nada).
    """

    def __init__(self):
        self.paros: list[tuple[int, int, ParoResumen]] = []
        self.repuestos: list[tuple[int, Repuesto]] = []
        self.creados: list[tuple] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        credenciales = jwt.decode(req.headers["authorization"].split()[1], CLAVE.public_key(), algorithms=["EdDSA"], options={"verify_aud": False})
        pyme = credenciales["pyme"]
        if credenciales["sub"] != "SA-02":
            return httpx.Response(403)
        if req.url.path.endswith("/paros/"):
            maquina = int(req.url.params["maquina_id"])
            desde = datetime.fromisoformat(req.url.params["desde"].replace("Z", "+00:00"))
            propios = [p for py, ma, p in self.paros if py == pyme and ma == maquina and p.inicio >= desde]
            return httpx.Response(200, json={"paros": [
                {"id": p.id, "inicio": p.inicio.isoformat(), "fin": p.fin.isoformat() if p.fin else None,
                 "tipo": p.tipo, "causa": p.causa} for p in propios
            ]})
        if req.url.path.endswith("/repuestos/"):
            texto = req.url.params.get("texto", "")
            palabras = {p.lower() for p in texto.split() if len(p) >= 4}
            encontrados = [r for py, r in self.repuestos
                           if py == pyme and any(palabra in r.nombre.lower() for palabra in palabras)]
            return httpx.Response(200, json={"repuestos": [
                {"id": r.id, "nombre": r.nombre, "precio": r.precio, "aprobado": True} for r in encontrados
            ]})
        if req.url.path.endswith("/borradores/"):
            cuerpo = json.loads(req.content)
            identificador = f"B-{len(self.creados) + 1}"
            self.creados.append((identificador, pyme, cuerpo["alerta_id"], cuerpo["repuesto_id"],
                                 cuerpo["cantidad"], "borrador"))
            return httpx.Response(201, json={"id": identificador})
        return httpx.Response(404)


class FabricaNucleoC03:
    """El adaptador real contra un C-03 falso: comprueba el contrato HTTP sin red."""
    nombre = "nucleo"

    def __init__(self):
        self._falso = FalsoC03()

    def _cliente(self):
        return ClienteNucleo("http://c03", CLAVE, _http(self._falso, "nucleo.openapi.yaml"))

    def paros(self, *sembrados: tuple[int, int, ParoResumen]):
        self._falso.paros.extend(sembrados)
        return self._cliente()

    def repuestos(self, *sembrados: tuple[int, Repuesto]):
        self._falso.repuestos.extend(sembrados)
        return self._cliente()

    def borradores(self):
        return self._cliente()

    def borradores_creados(self):
        return list(self._falso.creados)


class FabricaNim:
    """NIM simulado por MockTransport: salida JSON y conteo de tokens, sin red."""
    nombre = "nim"

    def __init__(self):
        self.solicitudes: list[dict] = []

    def modelo(self):
        def transporte(req: httpx.Request) -> httpx.Response:
            cuerpo = json.loads(req.content)
            self.solicitudes.append(cuerpo)
            contenido = json.dumps({"causa_probable": "Desgaste en husillo", "ids_citados": ["L-20481", "P-318"],
                                    "repuesto_id": 5, "cantidad": 1})
            return httpx.Response(200, json={
                "choices": [{"message": {"content": contenido}}],
                "usage": {"total_tokens": 123},
            })
        from openai import OpenAI
        cliente = OpenAI(api_key="prueba", base_url="http://nim", http_client=httpx.Client(transport=httpx.MockTransport(transporte)))
        return ModeloNim(api_key="prueba", base_url="http://nim", cliente=cliente, exigir_allowlist=False)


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


@pytest.fixture(autouse=True)
def sin_deriva_de_contrato():
    """DT-30: ninguna llamada de un falso se aparta del OpenAPI publicado."""
    DISCREPANCIAS.clear()
    yield
    assert not DISCREPANCIAS, "el falso o el cliente se aparta del contrato:\n" + "\n".join(DISCREPANCIAS)


@pytest.fixture(params=["memoria", "http"])
def fabrica_servicios(request):
    return {"memoria": FabricaMemoria, "http": FabricaHttp}[request.param]()


@pytest.fixture(params=["memoria", "nucleo"])
def fabrica_nucleo(request):
    return {"memoria": FabricaMemoria, "nucleo": FabricaNucleoC03}[request.param]()


@pytest.fixture(params=["memoria", "nim"])
def fabrica_modelo(request):
    return {"memoria": FabricaMemoria, "nim": FabricaNim}[request.param]()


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
