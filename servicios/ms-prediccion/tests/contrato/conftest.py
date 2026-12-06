"""Suites de contrato de los puertos de salida de C-05 (TL-2, SICP §2.1.3). Mismo patrón que ms-telemetria.

Cada suite se ejecuta contra TODOS los adaptadores de la fixture `fabrica`: el de memoria y el real, que para
los puertos HTTP es el cliente de producción contra un C-06 / C-03 falso (httpx.MockTransport). Los falsos
reproducen la API publicada de cada servicio, pero no se validan contra su OpenAPI (la imagen de C-05 no
incluye docs/): si C-06 cambia su API, hay que actualizar el falso a mano.
"""
from datetime import datetime, timedelta, timezone

import json

import httpx
import jwt
import pytest

from ms_prediccion.adaptadores.salida.clientes_http import ClienteAlertasNucleo, ClienteTelemetria
from ms_prediccion.dominio.modelos import LecturaResumen, PuntajeDeRiesgo

from tests.claves import PARES

CLAVE = PARES["SA-03"]


class FalsoC06:
    """GET /v1/lecturas de C-06 (adaptadores/entrada/api.py de ms-telemetria): SA-03 con `lecturas:leer` y su PYME."""

    def __init__(self):
        self.sembradas: list[tuple[int, int, LecturaResumen]] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        credenciales = jwt.decode(req.headers["authorization"].split()[1], CLAVE.public_key(), algorithms=["EdDSA"], options={"verify_aud": False})
        q = req.url.params
        pyme, maquina = int(q["pyme_id"]), int(q["maquina_id"])
        if credenciales["sub"] != "SA-03" or "lecturas:leer" not in credenciales["scope"].split() or credenciales["pyme"] != pyme:
            return httpx.Response(403)
        desde, hasta = datetime.fromisoformat(q["desde"]), datetime.fromisoformat(q["hasta"])
        propias = [x for p, m, x in self.sembradas if (p, m) == (pyme, maquina) and desde <= x.marca_de_tiempo < hasta]
        propias.sort(key=lambda x: x.marca_de_tiempo, reverse=True)
        return httpx.Response(200, json=[{"id": x.id, "marca_de_tiempo": x.marca_de_tiempo.isoformat(), "valores": x.valores} for x in propias])


class FalsoC03:
    """POST /api/interno/v1/alertas/ de C-03: SA-03 con `alertas:crear`; la PYME sale del token (RF-02)."""

    def __init__(self):
        self.creadas: list[tuple[int, int, float, float]] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        credenciales = jwt.decode(req.headers["authorization"].split()[1], CLAVE.public_key(), algorithms=["EdDSA"], options={"verify_aud": False})
        if credenciales["sub"] != "SA-03" or "alertas:crear" not in credenciales["scope"].split():
            return httpx.Response(403)
        cuerpo = json.loads(req.content)
        self.creadas.append((credenciales["pyme"], cuerpo["maquina_id"], cuerpo["puntaje"], cuerpo["umbral"]))
        return httpx.Response(201, json={"id": len(self.creadas)})  # C-03 devuelve el id de la Alerta creada


class FabricaMemoria:
    nombre = "memoria"

    def lecturas(self, *sembradas: tuple[int, int, LecturaResumen]):
        from ms_prediccion.adaptadores.salida import memoria
        proveedor = memoria.ProveedorDeLecturasMemoria()
        for pyme_id, maquina_id, lectura in sembradas:
            proveedor.sembrar(pyme_id, maquina_id, lectura)
        return proveedor

    def alertas(self):
        from ms_prediccion.adaptadores.salida import memoria
        self._publicador = memoria.PublicadorDeAlertasMemoria()
        return self._publicador

    def alertas_creadas(self) -> list[tuple[int, int, float, float]]:
        return [(x.pyme_id, x.maquina_id, x.valor, x.umbral) for x in self._publicador.creadas]


class FabricaHttp:
    nombre = "http"

    def lecturas(self, *sembradas: tuple[int, int, LecturaResumen]):
        falso = FalsoC06()
        falso.sembradas.extend(sembradas)
        http = httpx.Client(base_url="http://c06", transport=httpx.MockTransport(falso), follow_redirects=False)
        return ClienteTelemetria("http://c06", CLAVE, http)

    def alertas(self):
        self._c03 = FalsoC03()
        http = httpx.Client(base_url="http://c03", transport=httpx.MockTransport(self._c03), follow_redirects=False)
        return ClienteAlertasNucleo("http://c03", CLAVE, http)

    def alertas_creadas(self) -> list[tuple[int, int, float, float]]:
        return list(self._c03.creadas)


@pytest.fixture(params=["memoria", "http"])
def fabrica(request):
    return {"memoria": FabricaMemoria, "http": FabricaHttp}[request.param]()


@pytest.fixture
def ahora() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0) - timedelta(hours=1)


def lectura(id_: int, marca: datetime, **valores: float) -> LecturaResumen:
    return LecturaResumen(id=f"L-{id_}", marca_de_tiempo=marca, valores=valores or {"vibracion_mm_s": 7.8})


def puntaje(pyme_id: int, maquina_id: int, valor: float, calculado_en: datetime, umbral: float = 0.7) -> PuntajeDeRiesgo:
    return PuntajeDeRiesgo(pyme_id=pyme_id, maquina_id=maquina_id, valor=valor, umbral=umbral, calculado_en=calculado_en)
