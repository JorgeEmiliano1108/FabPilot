"""P-I01 (parte HTTP): lectura válida guardada, inválida 422 con registro; P-S04: token ajeno 403."""
import time
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from ms_telemetria.arranque.principal import montar
from ms_telemetria.dominio.casos_de_uso import ConsultarLecturas, RecibirLectura, RegistrarRechazoDeEsquema, ResumirCalidad
from ms_telemetria.dominio.modelos import CalidadDeMaquina, MotivoDeRechazo
from tests.claves import PARES, publicas, token
from ms_telemetria.adaptadores.salida.memoria import RepositorioLecturasMemoria
from tests.unidad.test_casos_de_uso import Rechazos, dispositivos_conocidos

CLAVES = publicas("SA-01", "SA-02", "SA-03")
AHORA = datetime.now(timezone.utc)


@pytest.fixture
def entorno():
    d, l, r = dispositivos_conocidos(), RepositorioLecturasMemoria(), Rechazos()
    app = montar(RecibirLectura(d, l, r), ConsultarLecturas(l), ResumirCalidad(r), RegistrarRechazoDeEsquema(d, r), CLAVES)
    return TestClient(app), l, r


def cuerpo(**extra):
    return {"dispositivo_id": "sim-01", "marca_de_tiempo": AHORA.isoformat(), "valores": {"vibracion_mm_s": 7.8}, **extra}


def con(token):
    return {"Authorization": f"Bearer {token}"}


def servicio(cuenta, scope="lecturas:leer", pyme=1, **extra):
    return token(cuenta, scope=scope, pyme=pyme, **extra)


def test_el_contrato_no_declara_autenticacion_ni_cuerpo_en_salud(entorno):
    """H-13: /salud es pública y sin cuerpo; declararle 401/403/422 enseña errores que no existen."""
    cliente, _, _ = entorno
    respuestas = cliente.app.openapi()["paths"]["/v1/salud"]["get"]["responses"]
    assert set(respuestas) == {"200"}


def test_lectura_valida_se_guarda(entorno):
    cliente, lecturas, _ = entorno
    r = cliente.post("/v1/ingesta/lecturas", json=cuerpo(), headers=con("token-sim-01"))
    assert r.status_code == 201 and r.json() == {"id": "L-1"} and len(lecturas.todas()) == 1


def test_fuera_de_esquema_es_422_con_registro_y_sin_eco(entorno):
    cliente, lecturas, rechazos = entorno
    r = cliente.post("/v1/ingesta/lecturas", json=cuerpo(valores={}), headers=con("token-sim-01"))
    assert r.status_code == 422 and lecturas.todas() == []
    assert r.json()["campos"] == ["valores"] and "7.8" not in r.text
    assert rechazos.registro == [("sim-01", "fuera de esquema: valores")]


def test_token_de_otro_dispositivo_es_403(entorno):
    cliente, lecturas, _ = entorno
    r = cliente.post("/v1/ingesta/lecturas", json=cuerpo(), headers=con("token-sim-02"))
    assert r.status_code == 403 and lecturas.todas() == []


def test_sin_token_o_token_desconocido_es_401(entorno):
    cliente, _, _ = entorno
    assert cliente.post("/v1/ingesta/lecturas", json=cuerpo()).status_code == 401
    assert cliente.post("/v1/ingesta/lecturas", json=cuerpo(), headers=con("inventado")).status_code == 401


def test_no_publica_documentacion_interactiva(entorno):
    cliente, _, _ = entorno
    assert [cliente.get(u).status_code for u in ("/docs", "/redoc", "/openapi.json")] == [404, 404, 404]


PARAMS = lambda **k: {"pyme_id": 1, "maquina_id": 7, "desde": (AHORA - timedelta(days=1)).isoformat(), "hasta": AHORA.isoformat(), **k}


@pytest.mark.parametrize("cuenta", ["SA-01", "SA-02", "SA-03"])
def test_cuentas_autorizadas_leen_con_su_alcance(entorno, cuenta):
    assert entorno[0].get("/v1/lecturas", params=PARAMS(), headers=con(servicio(cuenta))).status_code == 200


def test_sin_token_de_servicio_es_401_y_con_clave_ajena_tambien(entorno):
    cliente = entorno[0]
    assert cliente.get("/v1/lecturas", params=PARAMS()).status_code == 401
    assert cliente.get("/v1/lecturas", params=PARAMS(), headers=con(servicio("SA-02", clave=PARES["SA-04"]))).status_code == 401


# ADR 0006 v2 / A-1: el verificador solo acepta EdDSA, con la pública que indica `kid` y con `sub` igual a `kid`.
RECHAZADOS = {
    "firmado por otra cuenta con kid de SA-02": lambda: servicio("SA-02", clave=PARES["SA-01"]),
    "sub distinto de kid": lambda: token("SA-02", sub="SA-03"),
    "sin kid": lambda: servicio("SA-02", kid=False),
    "kid desconocido": lambda: servicio("SA-02", kid="SA-04"),
    "HS256": lambda: servicio("SA-02", clave="secreto-cualquiera-de-32-bytes!!", alg="HS256"),
    "alg none": lambda: jwt.encode({"sub": "SA-02", "scope": "lecturas:leer", "pyme": 1, "exp": int(time.time()) + 300},
                                   None, algorithm="none", headers={"kid": "SA-02"}),
    "vencido": lambda: servicio("SA-02", exp=int(time.time()) - 10),
    "sin pyme": lambda: servicio("SA-02", sin=("pyme",)),
    "pyme texto": lambda: servicio("SA-02", pyme="1"),
    "pyme booleana": lambda: servicio("SA-02", pyme=True),
    "sin scope": lambda: servicio("SA-02", sin=("scope",)),
    "basura": lambda: "no-es-un-jwt",
}


@pytest.mark.parametrize("caso", RECHAZADOS)
def test_token_de_servicio_mal_formado_o_falsificado_es_401(entorno, caso):
    assert entorno[0].get("/v1/lecturas", params=PARAMS(), headers=con(RECHAZADOS[caso]())).status_code == 401


def test_alcance_o_pyme_equivocados_son_403(entorno):
    cliente = entorno[0]
    assert cliente.get("/v1/lecturas", params=PARAMS(), headers=con(servicio("SA-02", scope="otra:cosa"))).status_code == 403
    assert cliente.get("/v1/lecturas", params=PARAMS(pyme_id=2), headers=con(servicio("SA-02", pyme=1))).status_code == 403  # PYME ajena


def test_un_dispositivo_no_puede_leer(entorno):
    assert entorno[0].get("/v1/lecturas", params=PARAMS(), headers=con("token-sim-01")).status_code == 401  # SA-05 no lee nada


def test_ultimas_lecturas_devuelve_una_por_maquina_solo_de_su_pyme(entorno):
    """DT-86: C-03 pide en una llamada la última Lectura de cada Máquina para decidir el Modo."""
    cliente, _, _ = entorno
    for marca in (AHORA - timedelta(hours=1), AHORA):
        assert cliente.post("/v1/ingesta/lecturas", json=cuerpo(marca_de_tiempo=marca.isoformat()),
                            headers=con("token-sim-01")).status_code == 201
    r = cliente.get("/v1/lecturas/ultimas", params={"pyme_id": 1}, headers=con(servicio("SA-01")))
    assert r.status_code == 200
    assert [(f["maquina_id"], datetime.fromisoformat(f["marca_de_tiempo"])) for f in r.json()] == [(7, AHORA)]
    assert r.json()[0]["marca_de_tiempo"].endswith("Z")  # ADR 0016: UTC con sufijo Z
    # Misma autorización que la consulta por ventana: sin token, con otro alcance o con otra PYME no se lee.
    assert cliente.get("/v1/lecturas/ultimas", params={"pyme_id": 1}).status_code == 401
    assert cliente.get("/v1/lecturas/ultimas", params={"pyme_id": 1},
                       headers=con(servicio("SA-01", scope="otra:cosa"))).status_code == 403
    assert cliente.get("/v1/lecturas/ultimas", params={"pyme_id": 2},
                       headers=con(servicio("SA-01", pyme=1))).status_code == 403


def test_los_errores_usan_el_mismo_formato_que_el_resto_de_la_api(entorno):
    cliente, _, _ = entorno
    for r in (cliente.post("/v1/ingesta/lecturas", json=cuerpo(), headers=con("token-sim-02")),   # 403
              cliente.post("/v1/ingesta/lecturas", json=cuerpo()),                                  # 401
              cliente.get("/ruta-que-no-existe")):                                                  # 404
        assert r.headers["content-type"].startswith("application/problem+json")
        assert set(r.json()) == {"type", "title", "status", "detail"}, r.json()


def test_un_error_inesperado_no_filtra_detalles():
    class Roto:
        def __call__(self, *a, **k):
            raise RuntimeError("secreto-interno: contraseña de la base")
    d, l, r = dispositivos_conocidos(), RepositorioLecturasMemoria(), Rechazos()
    cliente = TestClient(montar(Roto(), ConsultarLecturas(l), ResumirCalidad(r), RegistrarRechazoDeEsquema(d, r), CLAVES), raise_server_exceptions=False)
    resp = cliente.post("/v1/ingesta/lecturas", json=cuerpo(), headers=con("token-sim-01"))
    assert resp.status_code == 500 and resp.json()["detail"] == "Ocurrió un error. Inténtalo de nuevo."
    assert resp.headers["content-type"].startswith("application/problem+json")
    assert "secreto-interno" not in resp.text


def test_resumen_de_calidad_por_pyme_y_con_aislamiento(entorno):
    """ND-03: el Administrador ve aceptadas/rechazadas y motivos; otra PYME no ve nada."""
    cliente, _, rechazos = entorno
    rechazos.calidad_guardada = [CalidadDeMaquina(
        maquina_id=7, aceptadas=96, rechazadas=4,
        motivos=[MotivoDeRechazo(motivo="fuera de esquema: valores", conteo=4)])]
    params = {"pyme_id": 1, "desde": (AHORA - timedelta(days=1)).isoformat(), "hasta": AHORA.isoformat()}
    r = cliente.get("/v1/rechazos/resumen", params=params, headers=con(servicio("SA-01")))
    assert r.status_code == 200
    assert r.json() == [{"maquina_id": 7, "aceptadas": 96, "rechazadas": 4,
                         "motivos": [{"motivo": "fuera de esquema: valores", "conteo": 4}]}]
    assert cliente.get("/v1/rechazos/resumen", params=params).status_code == 401
    assert cliente.get("/v1/rechazos/resumen", params={**params, "pyme_id": 2},
                       headers=con(servicio("SA-01", pyme=1))).status_code == 403
    assert cliente.get("/v1/rechazos/resumen", params=params,
                       headers=con(servicio("SA-01", scope="otra:cosa"))).status_code == 403


def enviar(cliente, marca, **valores):
    return cliente.post("/v1/ingesta/lecturas", headers=con("token-sim-01"),
                        json=cuerpo(marca_de_tiempo=marca.isoformat(), valores=valores or {"vibracion_mm_s": 7.8}))


def test_una_lectura_de_mas_de_30_dias_es_422_con_registro(entorno):
    """DT-68: nadie rellena historial antiguo; un corte de red de días sí entra."""
    cliente, lecturas, rechazos = entorno
    r = enviar(cliente, AHORA - timedelta(days=30, minutes=5))
    assert r.status_code == 422 and r.headers["content-type"].startswith("application/problem+json")
    assert lecturas.todas() == [] and rechazos.registro == [("sim-01", "lectura demasiado antigua")]
    assert enviar(cliente, AHORA - timedelta(days=29)).status_code == 201


def test_reenviar_la_misma_lectura_no_la_duplica(entorno):
    cliente, lecturas, rechazos = entorno
    primera, segunda = enviar(cliente, AHORA), enviar(cliente, AHORA)
    assert (primera.status_code, segunda.status_code) == (201, 201) and primera.json() == segunda.json()
    assert len(lecturas.todas()) == 1 and rechazos.registro == []


def test_el_mismo_instante_con_otros_valores_es_409_y_no_cambia_lo_guardado(entorno):
    cliente, lecturas, rechazos = entorno
    enviar(cliente, AHORA, vibracion_mm_s=7.8)
    r = enviar(cliente, AHORA, vibracion_mm_s=0.1)
    assert r.status_code == 409 and r.headers["content-type"].startswith("application/problem+json")
    assert [x.valores for x in lecturas.todas()] == [{"vibracion_mm_s": 7.8}]
    assert rechazos.registro == [("sim-01", "lectura duplicada con otros valores")]
