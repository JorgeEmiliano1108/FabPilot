"""Entrega del Diagnóstico a C-03: token SA-02 con su alcance y evidencia legible (Matriz §6.2)."""
import json

import httpx

import jwt
import pytest

from ms_agentes.dominio.errores import ServicioExternoRechazo
from ms_agentes.adaptadores.salida.clientes_http import ClienteNucleo
from ms_agentes.dominio.modelos import Diagnostico, EstadoDiagnostico, EvidenciaCita

from tests.claves import PARES


def cliente(transport):
    return ClienteNucleo("http://c03", PARES["SA-02"], httpx.Client(
        base_url="http://c03", transport=transport, follow_redirects=False))


def diagnostico():
    return Diagnostico(
        estado=EstadoDiagnostico.COMPLETO,
        causa_probable="Desgaste del rodamiento",
        evidencia=["L-20481", "P-318"],
        evidencia_detalle=[
            EvidenciaCita(referencia="L-20481", tipo="lectura", resumen="vibracion_mm_s 7.8", fecha="2026-11-30T10:00:00+00:00"),
            EvidenciaCita(referencia="P-318", tipo="paro", resumen="Ruido en husillo", fecha="2026-11-29T09:00:00+00:00"),
        ],
    )


def test_entrega_con_sa02_y_su_alcance():
    vistos = []

    def manejador(req):
        token = jwt.decode(req.headers["authorization"].split()[1], PARES["SA-02"].public_key(), algorithms=["EdDSA"], options={"verify_aud": False})
        assert (token["sub"], token["pyme"], token["scope"].split()) == ("SA-02", 1, ["diagnosticos:crear"])
        assert req.url.path == "/api/interno/v1/diagnosticos/"
        vistos.append(json.loads(req.content))
        return httpx.Response(201, json={"id": 9})

    cliente(httpx.MockTransport(manejador)).guardar(
        pyme_id=1, maquina_id=7, alerta_id=42, diagnostico=diagnostico(), traza_id="t" * 32)

    cuerpo = vistos[0]
    assert (cuerpo["alerta_id"], cuerpo["maquina_id"], cuerpo["estado"], cuerpo["traza_id"]) == (42, 7, "completo", "t" * 32)
    assert cuerpo["duracion_ms"] == 0
    assert [c["resumen"] for c in cuerpo["evidencia"]] == ["vibracion_mm_s 7.8", "Ruido en husillo"]
    assert "pyme_id" not in cuerpo  # la PYME la fija el token


def test_las_etapas_se_informan_con_sa02_y_sin_pyme_en_el_cuerpo():
    vistos = []

    def manejador(req):
        token = jwt.decode(req.headers["authorization"].split()[1], PARES["SA-02"].public_key(), algorithms=["EdDSA"], options={"verify_aud": False})
        assert (token["sub"], token["pyme"], token["scope"].split()) == ("SA-02", 1, ["diagnosticos:crear"])
        assert req.url.path == "/api/interno/v1/diagnosticos/progreso/"
        vistos.append(json.loads(req.content))
        return httpx.Response(200, json={"id": 9, "estado": "en_proceso", "etapa": "redactando"})

    cliente(httpx.MockTransport(manejador)).informar_etapa(
        pyme_id=1, maquina_id=7, alerta_id=42, traza_id="t" * 32, etapa="redactando")

    assert vistos == [{"alerta_id": 42, "maquina_id": 7, "traza_id": "t" * 32, "etapa": "redactando"}]


def test_un_rechazo_de_c03_no_pasa_desapercibido():
    transport = httpx.MockTransport(lambda _: httpx.Response(403))
    with pytest.raises(ServicioExternoRechazo):
        cliente(transport).guardar(
            pyme_id=1, maquina_id=7, alerta_id=42, diagnostico=diagnostico(), traza_id="t" * 32)


def test_un_409_de_c03_al_crear_el_borrador_es_borrador_ya_creado():
    """DT-116: «Esa Alerta ya originó un Borrador» no es un fallo de C-03: es el dominio diciendo que ya está hecho."""
    from ms_agentes.dominio.errores import BorradorYaCreado
    with pytest.raises(BorradorYaCreado):
        cliente(httpx.MockTransport(lambda _: httpx.Response(409, json={"detail": "ya"}))).crear(1, 42, 5, 1)
